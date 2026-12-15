"""PC ARM replay. CE VID1 and completion trailer are test doubles, FF10 is the integer PE."""
import argparse
import json
from pathlib import Path
from struct import pack, unpack

from oasis_stock_ff10 import Replay, decoder, ce, BASE, UC_HOOK_CODE, planar_bytes, av
from verify_ce_vid1_video import Vid1, ALLOC, FREE, INIT, DECODE, CLEANUP, INPUT, OUTPUT
from sps15 import packets

TRAILER = OUTPUT + 768000
MARKER = 0x75


class Machine(Replay):
    def OutputDebugStringW(self, ptr, *args):
        if self.text(ptr).strip() == 'VID23 startup fill.':
            assert not any(self.cpu.mem_read(TRAILER, 32)) and self.decodes == 1
            assert not self.outputs
            # Retry must reassemble the AU from private bytes.
            self.cpu.mem_write(INPUT, bytes(len(self.packets[0])))
        return super().OutputDebugStringW(ptr, *args)

    def CreateFileW(self, name, *args):
        if self.text(name) == r'\DiskA\Application\NAVI\VID23.PC':
            assert not self.claim_open
            return -1 if self.mode == 'absent' else MARKER
        return super().CreateFileW(name, *args)

    def ReadFile(self, h, buf, n, count, *_):
        assert h == MARKER and n == 5
        marker = b'PC23!' if self.mode == 'extra' else b'PC23'
        self.cpu.mem_write(buf, marker)
        self.put(count, len(marker))
        return 1

    def CloseHandle(self, h, *args):
        return 1 if h == MARKER else super().CloseHandle(h, *args)

    def DeviceIoControl(self, h, cmd, req, n, status, width, actual):
        if cmd == ALLOC and self.buffers:
            assert self.word(req+8) == 768000 + 4096
            self.put(req+8, 768000)
            ok = Vid1.DeviceIoControl(self, h, cmd, req, n, status, width, actual)
            self.put(req+8, 768000+4096)
            return ok
        if cmd in (ALLOC, FREE):
            return Vid1.DeviceIoControl(self, h, cmd, req, n, status, width, actual)
        assert n == 556 and not any(self.cpu.mem_read(req+0x78, 12))
        self.events.append(cmd)
        self.put(status, 0)
        if cmd == INIT:
            self.put(req+0x74, 3)
        elif cmd == DECODE:
            i = self.decodes
            self.decodes += 1
            frame = max(0, i - int(self.mode != 'nonblack'))
            data = self.packets[frame]
            assert self.cpu.mem_read(INPUT, len(data)) == data
            assert unpack('<8I', self.cpu.mem_read(TRAILER, 32)) == (
                0x234c5345, i+1, INPUT+4096, len(data), 0, 0, 0, 0)
            self.put(req+4, 0)
            self.put(req+0x24, INPUT+4096)
            self.put(req+0x30, OUTPUT+4096)
            self.put(req+0x38, len(data))
            self.put(req+0x3c, int(frame % self.gop == 0))
            fill = self.mode == 'double-fill' or (i == 0 and self.mode != 'nonblack')
            self.cpu.mem_write(OUTPUT, b'\x80\x10'*384000 if fill else self.frames[frame])
            self.cpu.mem_write(TRAILER+16, pack('<4I', 0x23444f4e, i+1, OUTPUT+4096, len(data)))
            if i == self.reject:
                if self.mode in ('fault-first', 'bad-retry'):
                    self.put(TRAILER+20, i)  # stale sequence
                elif self.mode == 'flag':
                    self.put(req+0x3c, 1)
                elif self.mode == 'incomplete':
                    self.put(req+0x38, len(data)-1)
                else:
                    self.put(TRAILER+int(self.mode)*4, 0)
        else:
            assert cmd == CLEANUP and not any(self.cpu.mem_read(TRAILER, 32))
        return 1

    def packed(self, ctx, geometry, ptr, *args):
        assert ptr == geometry+24
        assert not any(self.cpu.mem_read(TRAILER, 32))
        self.cpu.mem_write(OUTPUT, bytes(768000))
        return super().packed(ctx, geometry, ptr, *args)


def verify(build):
    abi = json.loads((build/'abi.json').read_bytes())['i30usb.dll']
    assert abi['vid1_stream23'] and not abi.get('device_build')
    gop = 4
    p = list(packets(31, 30, gop))*2
    codec = decoder()
    refs = [planar_bytes(codec.decode(av.Packet(x))[0]) for x in p]
    surfaces = [bytes([i+1, 42])*384000 for i in range(len(p))]
    cases = [('D', 0), ('S', 0), ('absent', 0), ('extra', 0), ('split', 8), ('nonblack', 8),
             ('fault-first', 0), ('bad-retry', 0), ('double-fill', 0),
             ('flag', 1), ('incomplete', 1)] + [(str(i), 7 if i == 5 else 1) for i in range(8)]
    for mode, end in cases:
        q = Machine(build, mode)
        q.gop, q.reject, q.packets = gop, end+1, p
        if mode == 'fault-first':
            q.reject = 0
        if mode in ('nonblack', 'double-fill'):
            q.reject = -1
        q.frames = surfaces.copy()
        q.mount()
        step = q.table10['decoder_step']
        q.cpu.hook_add(UC_HOOK_CODE, q.capture_planes, begin=step, end=step)
        handle = (q.call('i30_video_open_selected', ord(mode)) if mode in ('D', 'S')
                  else q.open_decoder())
        limit = min(end+1, len(p))
        if mode == 'split':
            pos = p[0].index(b'\0\0\0\1\x68')
            assert q.send(handle, p[0][:pos]) == 0 and not q.commands()
            assert q.send(handle, p[0][pos:], p[0]) == 1
            q.play(handle, p[1:limit])
        else:
            q.play(handle, p[:limit])
        expected = q.frames[:end] + refs[end:limit]
        assert q.outputs == expected, (mode, q.events, list(map(len, q.outputs)))
        if mode in ('D', 'S'):
            assert ('FF10: opened scalar' in q.events) == (mode == 'D')
        q.close(handle)
        if mode in ('fault-first', 'bad-retry'):
            assert q.decodes == q.reject+1 and q.claim_open and q.device_open
        elif mode == 'double-fill':
            assert q.decodes == 2 and q.commands()[-3:] == [CLEANUP, FREE, FREE]
        elif end == 0:
            assert not q.commands() and not q.claim_open
        elif end < len(p):
            assert q.decodes == end+2 and q.claim_open and q.device_open and len(q.buffers) == 2
        else:
            assert q.commands()[-3:] == [CLEANUP, FREE, FREE]
            assert q.decodes == len(p) + int(mode == 'split')
            assert 'FF10: opened scalar' not in q.events
        assert q.events.count('VID23 startup fill.') == int(q.decodes > 1 and mode != 'nonblack')
        assert q.run(q.entry, (BASE, 0, 0)) == 1
        assert not q.allocations and not q.loaded
        print(mode, list(map(len, q.outputs)), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('--rom-exports', required=True, type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Assertions required')
    ce.FORMAT = args.rom_exports.resolve(strict=True)
    verify(args.build)
