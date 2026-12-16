"""ARM scalar fallback regression with four recorded stock UYVY buffers.

Run with build_ff10.py stock21 output and the directory containing the
fixture.1.uyvy ... fixture.4.uyvy dumps from oasis_stock_core.py.
VID1 is a replay here. No DSP or WinCE guest is executed.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R2

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from verify_ff10 import Native, ce, BASE
from verify_ce_vid1_known_stream import Snapshot, fixture, planar_bytes, decoder, av
from verify_ce_vid1_video import Vid1, DECODE, OUTPUT

HASHES = [
    '6857c95ece8b5ee6f0f6833e5736220d7e0a64e06a88998b8c02e998f6f340c8',
    '2f7a3df1d89f9f556213c601161ebd9acd1e329f688aed0f277889d5c13841df',
    'cded467ee0bd5e931990f4dd59b488d645bbece1de001e3568492234704343f9',
    'ecece8b5ac3a2d2ad055e5700ba9283531b968dd02ad3fe64d5fe6f0e1c68e81',
]


class Replay(Snapshot):
    mount = Native.mount
    loaded = False
    InterlockedCompareExchange = Native.InterlockedCompareExchange
    InterlockedExchange = Native.InterlockedExchange
    LoadLibraryW = Native.LoadLibraryW
    GetProcAddressW = Native.GetProcAddressW
    FreeLibrary = Native.FreeLibrary
    instruction_limit = 500000000
    timeout_us = 90000000

    def LocalAlloc(self, flags, size, *_):
        addr = self.heap_next
        self.heap_next += (size+15) & ~15
        assert self.heap_next <= 0x23000000
        self.allocations[addr] = size
        return addr

    def LocalFree(self, addr, *_):
        del self.allocations[addr]
        return 0

    def DeviceIoControl(self, h, cmd, req, size, output, width, actual):
        ok = Vid1.DeviceIoControl(self, h, cmd, req, size, output, width, actual)
        if cmd == DECODE:
            i = self.decodes-1
            assert self.expected == self.packets[i]
            self.put(req+4, 0)
            self.put(req+0x38, len(self.packets[i]))
            self.put(req+0x3c, int(i == 0))
            late = i == 3 and self.mode == 'late-fault'
            self.cpu.mem_write(OUTPUT, self.frames[i-1 if late else i])
            if not i and self.mode == 'zero-luma':
                self.cpu.mem_write(OUTPUT, b'\x80\0'*384000)
        return ok

    def capture_planes(self, cpu, pc, size, user):
        self.plane_info = cpu.reg_read(UC_ARM_REG_R2)

    def planar(self, ctx, geometry, ptr, *rest):
        if ptr:
            return super().planar(ctx, geometry, ptr, *rest)
        # Mirror FF10's synchronous private planar publisher.
        meta = unpack('<8I', self.cpu.mem_read(self.plane_info, 32))
        assert meta[:2] == (800, 480)
        pixels = bytearray()
        for n, div in enumerate((1, 2, 2)):
            for row in range(480//div):
                pixels.extend(self.cpu.mem_read(meta[2+n] + row*meta[5+n], 800//div))
        self.outputs.append(bytes(pixels))
        return 1


def verify(build, data):
    abi = json.loads((build/'abi.json').read_bytes())['i30usb.dll']
    p, _ = fixture(800, 480, 'baseline', 30, 1500)
    assert abi['vid1_stock_stream'] == sha256(b''.join(p)).hexdigest()
    frames = [(data/f'fixture.{i}.uyvy').read_bytes() for i in range(1, 5)]
    assert [sha256(x).hexdigest() for x in frames] == HASHES
    codec = decoder()
    ref = [planar_bytes(codec.decode(av.Packet(packet))[0]) for packet in p]
    for mode in ('late-fault', 'split', 'unknown', 'missing', 'fifth', 'zero-luma'):
        q = Replay(build, mode)
        q.frames, q.packets = frames, p
        q.mount()
        step = q.table10['decoder_step']
        q.cpu.hook_add(UC_HOOK_CODE, q.capture_planes, begin=step, end=step)
        handle = q.open_decoder()
        if mode == 'unknown':
            altered = bytearray(p[0])
            altered[70] ^= 2  # SEI only
            assert q.play(handle, [bytes(altered)]) == ref[:1]
            assert not q.commands() and not q.open_attempts
        elif mode == 'split':
            assert q.send(handle, p[0][:27]) == 0 and q.send(handle, p[0][27:35]) == 0
            assert not q.commands()
            assert q.send(handle, p[0][35:], p[0]) == 1
            q.play(handle, p[1:])
            assert q.outputs == ref[:1] + frames[1:]
        elif mode == 'zero-luma':
            assert q.play(handle, p) == ref and q.decodes == 1
            assert q.claim_open and len(q.buffers) == 2
        elif mode == 'missing':
            assert q.play(handle, p) == ref[:1] + frames[1:]
        elif mode == 'fifth':
            assert q.play(handle, p + p[:1]) == ref[:1] + frames[1:] + ref[:1]
            assert q.decodes == 4
        else:
            assert q.play(handle, p) == ref[:1] + frames[1:3] + ref[3:]
            assert q.claim_open and q.device_open and len(q.buffers) == 2
        q.close(handle)
        assert ('FF10: opened scalar' in q.events) == (mode != 'missing')
        assert q.run(q.entry, (BASE, 0, 0)) == 1
        assert not q.allocations and not q.loaded
        print(mode, list(map(len, q.outputs)), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('data', type=Path)
    parser.add_argument('--rom-exports', required=True, type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Assertions required')
    ce.FORMAT = args.rom_exports.resolve(strict=True)
    verify(args.build, args.data)
