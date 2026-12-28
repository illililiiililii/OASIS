"""PC ARM replay. CE VID1 and completion trailer are test doubles, FF10 is the integer PE."""
import argparse
import gc
import json
from pathlib import Path
from struct import pack, unpack

from oasis_stock_ff10 import Replay, decoder, ce, BASE, UC_HOOK_CODE, planar_bytes, av
from verify_ce_vid1_video import Vid1, ALLOC, FREE, INIT, DECODE, CLEANUP, INPUT, OUTPUT
from sps15 import packets

TRAILER = OUTPUT + 768000
MARKER = 0x75
# Keep synthetic CPU addresses distinct from the modeled .061 VIDEO pool.
INPUT_PA, OUTPUT_PA = 0x83600000, 0x8364b000


class Machine(Replay):
    def OutputDebugStringW(self, ptr, *args):
        if self.text(ptr).strip() == 'VID23 startup fill.':
            assert not any(self.cpu.mem_read(TRAILER, 64)) and self.decodes == 1
            assert not self.outputs
            # Retry must reassemble the AU from private bytes.
            self.cpu.mem_write(INPUT, bytes(len(self.packets[0])))
        return super().OutputDebugStringW(ptr, *args)

    def CreateFileW(self, name, *args):
        if self.text(name) == r'\DiskA\Application\NAVI\VID23.PC':
            assert not self.claim_open or self.mode == "other-owner"
            return -1 if self.mode == 'absent' else MARKER
        if self.mode == 'dmb-busy' and self.text(name) == 'VID1:':
            # Model the driver refusing a second client. This does not
            # assert that the actual DMB application honors our event.
            assert self.claim_open and self.device_open
            self.open_attempts += 1
            return -1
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
        if cmd == ALLOC:
            second = bool(self.buffers)
            if second:
                assert self.word(req+8) == 768000 + 4096
                self.put(req+8, 768000)
            ok = Vid1.DeviceIoControl(self, h, cmd, req, n, status, width, actual)
            if second:
                self.put(req+8, 768000+4096)
            if ok:
                self.put(req+4, OUTPUT_PA if second else INPUT_PA)
            return ok
        if cmd == FREE:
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
            token = TRAILER + (i % 2)*32
            assert not any(self.cpu.mem_read(TRAILER + (1-i%2)*32, 32))
            assert unpack('<8I', self.cpu.mem_read(token, 32)) == (
                0x244c5345, i+1, INPUT_PA, len(data), 0, 0, 0, 0)
            self.put(req+4, 0)
            self.put(req+0x24, INPUT_PA)
            self.put(req+0x30, OUTPUT_PA)
            self.put(req+0x38, len(data))
            is_idr = frame % self.gop == 0 or (self.mode == 'gap' and frame == self.gop+1)
            self.put(req+0x3c, int(is_idr))
            fill = self.mode == 'double-fill' or (i == 0 and self.mode != 'nonblack')
            self.cpu.mem_write(OUTPUT, b'\x80\x10'*384000 if fill else self.frames[frame])
            self.cpu.mem_write(token+16, pack('<4I', 0x23424c4b if self.mode == 'real-black' and i == 1 else 0x23444f4e, i+1, OUTPUT_PA, len(data)))
            if i == self.reject:
                if self.mode == 'redirect-csc':
                    self.put(req+0x78, 0x75720000)
                elif self.mode == 'false-black':
                    self.put(token+16, 0x23424c4b)
                elif self.mode in ('fault-first', 'bad-retry'):
                    self.put(token+20, i)  # stale sequence
                elif self.mode == 'flag':
                    self.put(req+0x3c, 1)
                elif self.mode == 'incomplete':
                    self.put(req+0x38, len(data)-1)
                else:
                    self.put(token+int(self.mode)*4, 0)
        else:
            assert cmd == CLEANUP and not any(self.cpu.mem_read(TRAILER, 64))
        return 1

    def packed(self, ctx, geometry, ptr, *args):
        assert ptr == geometry+24
        assert not any(self.cpu.mem_read(TRAILER, 64))
        self.cpu.mem_write(OUTPUT, bytes(768000))
        if self.mode == 'revoked' and self.decodes == 4:
            return 0xffffffff
        return super().packed(ctx, geometry, ptr, *args)


def transitions(build):
    """Mutate the next GOP and observe the last submitted AU and visible pixels."""
    from verify_ce_vid1_matrix import fixture
    gop = 3
    units = list(packets(31, 30, gop))
    surfaces = [bytes([i+1, 42])*384000 for i in range(gop*2)]
    for mode in ('split-next', 'changed-sps', 'resize', 'truncated-nal', 'gap'):
        q = Machine(build, mode)
        q.gop, q.reject, q.packets = gop, -1, units * 2
        q.frames = surfaces
        q.mount()
        step = q.table10['decoder_step']
        q.cpu.hook_add(UC_HOOK_CODE, q.capture_planes, begin=step, end=step)
        h = q.open_decoder()
        assert q.play(h, units) == surfaces[:gop]
        calls = q.commands()
        assert calls == [ALLOC, ALLOC, INIT] + [DECODE]*(gop+1)
        if mode == 'split-next':
            data = units[0]
            pps = data.index(b'\0\0\0\1\x68')
            end = data.index(b'\0\0\1', pps+5)
            for part in (data[:pps], data[pps:end]):
                assert q.send(h, part) == 0 and q.commands() == calls
                assert q.outputs == surfaces[:gop]
            assert q.send(h, data[end:], data) == 1
            assert q.play(h, units[1:]) == surfaces[gop+1:]
            assert q.outputs == surfaces
            assert 'FF10: opened scalar' not in q.events
        elif mode == 'changed-sps':
            changed = list(packets(30, 27, 2))
            codec = decoder()
            oracle = [planar_bytes(codec.decode(av.Packet(x))[0]) for x in changed]
            assert q.play(h, changed) == oracle, q.events
            assert q.commands() == calls + [CLEANUP, FREE, FREE]
        elif mode in ('resize', 'truncated-nal'):
            # A resolution change is outside FF10's fixed 800x480 contract.
            # A truncated slice cannot be recovered. Neither can display old pixels.
            data = (fixture(320, 240, 'baseline', 30, 500)[0][0] if mode == 'resize'
                    else b'\0\0\0\1\x41')
            result = q.send(h, data)
            assert q.commands() == calls + [CLEANUP, FREE, FREE]
            assert result == 0xffffffff and q.outputs == surfaces[:gop], (result, q.events)
        else:
            assert q.play(h, units[:1]) == surfaces[gop:gop+1]
            old = q.commands()
            # Losing reference 1 makes 2 invalid. A late 1 cannot re-arm the decoder.
            assert q.send(h, units[2]) == 0 and q.send(h, units[1]) == 0
            assert q.commands() == old and q.outputs == surfaces[:gop+1]
            assert q.events.count('VID23 reference gap. Waiting for IDR.') == 1
            q.packets[gop+1:] = units[:2]
            assert q.play(h, units[:2]) == surfaces[gop+1:]
            assert 'FF10: opened scalar' not in q.events
        q.close(h)
        assert not q.claim_open and not q.device_open and not q.buffers
        assert q.run(q.entry, (BASE, 0, 0)) == 1
        assert not q.allocations and not q.loaded
        print(mode, list(map(len, q.outputs)), flush=True)
        del q
        gc.collect()


def continuity(build):
    from ce_level16 import align, nal, seed, step, ue
    # POC type 2 with four-bit frame_num. The disposable P omits
    # dec_ref_pic_marking and skips all 1500 macroblocks.
    first = b''.join(seed())
    disposable = nal(1, align(ue(0)*3 + '0001' + '00' + ue(0) + ue(1) + ue(1500) + '1'))
    for mode in ('wrap', 'non-reference', 'duplicate'):
        q = Machine(build, mode)
        q.gop, q.reject = 30, -1
        q.packets = [first] + [step(i) for i in range(1, 18)]
        q.frames = [bytes([i+1, 42])*384000 for i in range(18)]
        q.mount()
        step_pc = q.table10['decoder_step']
        q.cpu.hook_add(UC_HOOK_CODE, q.capture_planes, begin=step_pc, end=step_pc)
        h = q.open_decoder()
        if mode == 'wrap':
            assert q.play(h, q.packets) == q.frames
            assert q.decodes == 19 and 'FF10: opened scalar' not in q.events
        elif mode == 'duplicate':
            assert q.play(h, q.packets[:2]) == q.frames[:2]
            assert q.send(h, step(1)) == 0 and q.send(h, step(2)) == 0
            assert q.decodes == 3 and q.outputs == q.frames[:2]
        else:
            codec = decoder()
            pictures = [first, disposable, step(1)]
            oracle = [planar_bytes(codec.decode(av.Packet(x))[0]) for x in pictures]
            assert q.play(h, pictures) == q.frames[:1] + oracle[1:]
            assert q.decodes == 2 and 'FF10: opened scalar' in q.events
        q.close(h)
        assert not q.claim_open and not q.device_open and not q.buffers
        assert q.run(q.entry, (BASE, 0, 0)) == 1
        assert not q.allocations and not q.loaded
        print(mode, list(map(len, q.outputs)), flush=True)
        del q
        gc.collect()


def long_gop(build):
    from ce_level16 import seed, step
    first = b''.join(seed())
    for fail in (False, True):
        q = Machine(build, '5')
        q.gop, q.reject = 36, 35 if fail else -1
        q.packets = [first] + [step(i) for i in range(1,36)] + [first, step(1)]
        q.frames = [bytes([i+1,42])*384000 for i in range(len(q.packets))]
        q.mount()
        pc = q.table10['decoder_step']
        q.cpu.hook_add(UC_HOOK_CODE, q.capture_planes, begin=pc, end=pc)
        h = q.open_decoder()
        q.play(h, q.packets[:34])
        assert q.outputs == q.frames[:34] and q.decodes == 35
        assert q.events.count('VID23 recovery waits for IDR.') == 1
        if fail:
            for au in q.packets[34:36]:
                assert q.send(h, au) == 0
            assert q.decodes == 36 and q.outputs == q.frames[:34]
            codec = decoder()
            refs = [planar_bytes(codec.decode(av.Packet(x))[0]) for x in q.packets[36:]]
            q.play(h, q.packets[36:])
            assert q.outputs == q.frames[:34]+refs
        else:
            q.play(h, q.packets[34:])
            assert q.outputs == q.frames and q.decodes == 39
        q.close(h)
        assert bool(q.claim_open) == fail and bool(q.device_open) == fail
        assert q.run(q.entry, (BASE,0,0)) == 1
        assert not q.allocations and not q.loaded
        print('long GOP', fail, q.decodes, flush=True)
        del q
        gc.collect()


def recovery(build):
    """Cold recovery must start on a complete IDR, even with the LCD hidden."""
    from ce_level16 import seed, step
    from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1
    fresh = list(packets(30, 27, 2))
    pps = fresh[0].index(b'\0\0\0\1\x68')
    body = fresh[0].index(b'\0\0\1', pps+5)
    codec = decoder()
    refs = [planar_bytes(codec.decode(av.Packet(x))[0]) for x in fresh]
    for mode in ('gap-new', 'gap-split', 'gap-no-pps', 'gap-damaged', 'long-hidden'):
        q = Machine(build, '5' if mode == 'long-hidden' else mode)
        q.gop, q.reject = 36, 34 if mode == 'long-hidden' else -1
        q.packets = [b''.join(seed())] + [step(i) for i in range(1,34)]
        q.frames = [bytes([12, 42])*384000]*34
        q.mount()
        software = []
        def capture(cpu, pc, size, user):
            q.capture_planes(cpu, pc, size, user)
            ptr, count = cpu.reg_read(UC_ARM_REG_R0), cpu.reg_read(UC_ARM_REG_R1)
            assert 0 < count <= 524288
            software.append(bytes(cpu.mem_read(ptr, count)))
        pc = q.table10['decoder_step']
        q.cpu.hook_add(UC_HOOK_CODE, capture, begin=pc, end=pc)
        h = q.open_decoder()
        if mode == 'long-hidden':
            for au in q.packets[:33]:
                assert q.send(h, au) == 1
                assert q.outputs.pop() == q.frames[0]
            assert q.send(h, q.packets[33]) == 0 and q.decodes == 35
            assert q.send(h, step(34)) == 0 and not software
            target, q.target = q.target, 0
            assert q.send(h, fresh[0]) == 0 and not q.outputs
            q.target = target
            assert q.play(h, fresh[1:]) == refs[1:]
            assert software == fresh and q.decodes == 35
        else:
            assert q.play(h, q.packets[:1]) == q.frames[:1]
            assert q.send(h, step(2)) == 0 and q.decodes == 2
            if mode == 'gap-new':
                assert q.play(h, fresh) == refs and software == fresh
            else:
                assert q.send(h, fresh[0][:pps]) == 0
                assert q.commands()[-3:] == [CLEANUP, FREE, FREE]
                if mode == 'gap-split':
                    assert q.send(h, fresh[0][pps:body]) == 0
                    assert not software and q.outputs == q.frames[:1]
                    assert q.play(h, [fresh[0][body:], fresh[1]]) == refs
                    assert len(software) == 2
                else:
                    if mode == 'gap-damaged':
                        assert q.send(h, b'\0\0\0\1\x68') == 0xffffffff
                    assert q.send(h, fresh[0][body:]) == 0xffffffff
                    assert not software and q.outputs == q.frames[:1]
            assert q.decodes == 2
        q.close(h)
        assert q.claim_open == q.device_open == (mode == 'long-hidden')
        assert q.run(q.entry, (BASE, 0, 0)) == 1
        assert not q.allocations and not q.loaded
        print(mode, q.decodes, len(software), flush=True)
        del q
        gc.collect()


def verify(build):
    abi = json.loads((build/'abi.json').read_bytes())['i30usb.dll']
    assert abi['vid1_stream23'] and not abi.get('device_build')
    gop = 4
    p = list(packets(31, 30, gop))*2
    codec = decoder()
    refs = [planar_bytes(codec.decode(av.Packet(x))[0]) for x in p]
    surfaces = [bytes([i+1, 42])*384000 for i in range(len(p))]
    cases = [('D', 0), ('S', 0), ('absent', 0), ('extra', 0), ('other-owner', 0), ('dmb-busy', 0), ('no-device', 0), ('split', 8), ('revoked', 8), ('nonblack', 8),
             ('fault-first', 0), ('bad-retry', 0), ('redirect-csc', 0), ('false-black', 0),
             ('double-fill', 0), ('real-black', 8),
             ('flag', 1), ('incomplete', 1)] + [(str(i), 7 if i == 5 else 1) for i in range(8)]
    for mode, end in cases:
        q = Machine(build, mode)
        q.claim_open = mode == 'other-owner'
        q.device_open = mode == 'dmb-busy'
        q.gop, q.reject, q.packets = gop, end+1, p
        if mode in ('fault-first', 'redirect-csc'):
            q.reject = 0
        if mode in ('nonblack', 'double-fill', 'real-black', 'revoked'):
            q.reject = -1
        q.frames = surfaces.copy()
        if mode == 'real-black':
            q.frames[0] = bytes([128,16])*384000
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
        elif mode == 'revoked':
            for i, au in enumerate(p[:limit]):
                assert q.send(handle, au) == int(i != 2)
            assert q.events.count('VID24 packed presentation suppressed.') == 1
        else:
            q.play(handle, p[:limit])
        expected = q.frames[:end] + refs[end:limit]
        if mode == 'revoked':
            del expected[2]
        assert q.outputs == expected, (mode, q.events, list(map(len, q.outputs)))
        if mode in ('D', 'S'):
            assert ('FF10: opened scalar' in q.events) == (mode == 'D')
        q.close(handle)
        if mode in ('fault-first', 'bad-retry', 'redirect-csc', 'false-black'):
            assert any(q.cpu.mem_read(TRAILER, 64))
            assert q.decodes == q.reject+1 and q.claim_open and q.device_open
        elif mode == 'double-fill':
            assert q.decodes == 2 and q.commands()[-3:] == [CLEANUP, FREE, FREE]
        elif mode in ('other-owner', 'dmb-busy', 'no-device'):
            assert not q.commands() and not q.buffers
            assert q.open_attempts == int(mode != 'other-owner')
            assert q.claim_open == (mode == 'other-owner')
            assert q.device_open == (mode == 'dmb-busy')
        elif end == 0:
            assert not q.commands() and not q.claim_open
        elif end < len(p):
            assert q.decodes == end+2 and q.claim_open and q.device_open and len(q.buffers) == 2
        else:
            assert q.commands()[-3:] == [CLEANUP, FREE, FREE]
            assert q.decodes == len(p) + int(mode in ('split', 'real-black', 'revoked'))
            assert 'FF10: opened scalar' not in q.events
        assert q.events.count('VID23 startup fill.') == int(q.decodes > 1 and mode != 'nonblack')
        if mode == 'bad-retry':
            # Same process, same named claim. A newly opened decoder must
            # not reacquire or free buffers quarantined by the last one.
            retained = q.commands(), list(q.buffers), q.open_attempts, q.decodes
            trailer = bytes(q.cpu.mem_read(TRAILER,64))
            q.mode = 'other-owner'
            reopened = q.open_decoder()
            assert reopened and q.play(reopened, p[:2]) == refs[:2]
            q.close(reopened)
            assert retained == (q.commands(),q.buffers,q.open_attempts,q.decodes)
            assert q.claim_open and q.device_open and q.cpu.mem_read(TRAILER,64) == trailer
            print('reopen-quarantine',len(q.buffers),flush=True)
        assert q.run(q.entry, (BASE, 0, 0)) == 1
        assert not q.allocations and not q.loaded
        print(mode, list(map(len, q.outputs)), flush=True)
        del q
        gc.collect()
    transitions(build)
    continuity(build)
    long_gop(build)
    recovery(build)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('--rom-exports', required=True, type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Assertions required')
    ce.FORMAT = args.rom_exports.resolve(strict=True)
    verify(args.build)
