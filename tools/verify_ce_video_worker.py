"""Run a linked CE projection session under deterministic ARM task interleaving.

Only CE calls and the secure wire are simulated. The worker, the owner loop,
the H.264 decoder, ACK generation and BGRA conversion are the built ARM code.
"""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack

from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_PC

import emulate_ce_usb
from emulate_ce_usb import RAM, MARK, STACK
from verify_ce_vid1_matrix import fixture
from verify_ce_vid1_video import Vid1, PACKET, HEAP

THREAD = 0x100
WINDOW = 0x200
WIRE = RAM + 0x100


class Session(Vid1):
    instruction_limit = 0

    def __init__(self, build, scenario, packets):
        super().__init__(build, 'software-selected', 800, 480)
        self.scenario = scenario
        self.log = []
        self.frames = []
        self.live = {}
        self.next_handle = 10
        self.worker = self.exited = self.switch = False
        self.task = None
        self.poll_return = self.hook('poll_returned')
        self.cpu.mem_write(WIRE, pack('<4I', 1, self.hook('send'), self.hook('receive'), self.hook('presented')))
        self.rx = 0
        if 'exchange_media' in self.functions:
            # Only this bench DLL layout has been cross-checked in ARM disassembly.
            assert sha256((build / 'i30usb.dll').read_bytes()).hexdigest() == (
                '3fe09c4f43c5b7c1d3119b8173682457b1b41512cf6a26b5398e9e25108ef725')
            self.rx = self.LocalAlloc(0, 0x14000)
            self.put(WIRE, WIRE + 32)
            self.put(WIRE + 32, self.rx)
            self.put(WIRE + 16, self.base + self.functions['exchange_media'])
        self.queue = [
            (3, 4, bytes.fromhex('000708001003')),
            (3, 0, bytes.fromhex('80000803')),
            (3, 0, bytes.fromhex('80010881011000')),
            (3, 0, bytes.fromhex('80071001')),
        ]
        for packet in packets:
            self.queue.append((3, 0, bytes(10) + packet))
            if scenario == 'revoked':
                self.queue.extend([(3, 0, bytes.fromhex('80071002')), 'worker', 'poll'])
                break
            if scenario == 'late_revoke':
                # Finish the blit, lose focus, then re-grant before collecting done.
                self.queue.extend(['worker', (3, 0, bytes.fromhex('80071002')),
                                   (3, 0, bytes.fromhex('80071001')), 'poll'])
                break
            if scenario == 'shutdown':
                break
            self.queue.append((0, 0, bytes.fromhex('000b0801')))
            self.queue.append((0, 0, bytes.fromhex('00120801')))
            if scenario == 'normal':
                self.queue.extend(['worker', 'poll'])
            if scenario == 'burst' and packet is packets[-1]:
                self.queue.extend(['worker', 'poll'])
        self.queue.append((0, 0, bytes.fromhex('000f')))

    def CreateFileW(self, path, *_):
        assert self.text(path).endswith('i30-aa-accel.opt')
        self.error = 2
        return -1

    def CreateEventW(self, attrs, manual, initial, name, *_):
        h = self.next_handle
        self.next_handle += 1
        if self.scenario == 'noevent' and not name and not manual and self.calls['CreateEventW'] == 4:
            return 0
        self.live[h] = [manual, initial, self.text(name) if name else '']
        return h

    def EventModify(self, h, operation, *_):
        assert operation in (2, 3)
        self.live[h][1] = operation == 3
        return 1

    def CreateThread(self, security, stack, entry, arg, flags, tid, *_):
        if self.scenario == 'fallback':
            return 0
        assert entry == self.base + self.functions['video_worker']
        self.task = (entry, arg)
        return THREAD

    def WaitForSingleObject(self, h, timeout, *_):
        if h == THREAD:
            assert not self.worker
            if self.exited:
                return 0
            if timeout:
                self.switch = True
                return None
            return 258
        manual, ready, _ = self.live[h]
        if ready:
            if not manual:
                self.live[h][1] = False
            return 0
        if self.worker and timeout:
            self.switch = True
            return None
        return 258

    def Sleep(self, ms, *_):
        assert self.scenario == 'burst' and not self.worker
        self.switch = True
        return 0

    def CloseHandle(self, h, *_):
        if h == THREAD:
            assert self.exited
        else:
            self.live.pop(h)
        return 1

    def LocalAlloc(self, flags, size, *_):
        assert size <= 2 * 1024 * 1024
        return self.HeapAlloc(HEAP, flags, size)

    def LocalFree(self, addr, *_):
        self.HeapFree(HEAP, 0, addr)
        return 0

    def FindWindowW(self, name, *_):
        return WINDOW if name and self.text(name) == 'I30.GD13MY.VideoSurface.1' else 0

    def GetForegroundWindow(self, *_):
        return WINDOW

    def GetDC(self, window, *_):
        assert window == WINDOW
        return 2

    def ReleaseDC(self, window, dc, *_):
        assert (window, dc) == (WINDOW, 2)
        return 1

    def StretchDIBits(self, dc, x, y, w, *_):
        assert self.worker == (self.scenario not in ('fallback', 'noevent', 'reference'))
        args = unpack('<9I', self.cpu.mem_read(self.cpu.reg_read(UC_ARM_REG_SP), 36))
        assert (dc, x, y, w, args[0]) == (2, 0, 0, 800, 480)
        self.frames.append(bytes(self.cpu.mem_read(args[5], 800 * 480 * 4)))
        self.log.append('paint')
        return 480

    def send(self, context, channel, flags, message, size, *_):
        assert not self.worker
        data = bytes(self.cpu.mem_read(message, size))
        if channel == 3 and data[:2] == bytes.fromhex('8004'):
            assert data == bytes.fromhex('80040881011001')
            self.log.append('ack')
        if channel == 0 and data[:2] == bytes.fromhex('0013'):
            assert data == bytes.fromhex('001308031000')  # Playback disabled. Preserve stock ownership.
            self.log.append('focus')
        if channel == 0 and data[:2] == bytes.fromhex('000c'):
            self.log.append('pong')
        return 1

    def presented(self, *_):
        assert not self.worker
        self.log.append('first')
        return 0

    def poll_returned(self, result, *_):
        assert result == 1 and not self.worker
        self.cpu.context_restore(self.owner_wait)
        self.cpu.reg_write(UC_ARM_REG_PC, self.word(WIRE + 8))
        return None

    def receive(self, context, channel, flags, dest, poll, arg, *_):
        assert not self.worker and self.queue
        item = self.queue.pop(0)
        if item == 'worker':
            self.switch = True
            return None
        if item == 'poll':
            assert poll == self.base + self.functions['poll_projection']
            self.owner_wait = self.cpu.context_save()
            self.cpu.reg_write(UC_ARM_REG_R0, arg)
            self.cpu.reg_write(UC_ARM_REG_LR, self.poll_return)
            self.cpu.reg_write(UC_ARM_REG_PC, poll)
            return None
        ch, fl, data = item
        self.put(channel, ch)
        self.put(flags, fl)
        if self.rx and ch == 3 and data[:2] == bytes(2):
            slot = self.rx + 0x132d4
            if not self.word(slot):
                self.put(slot, self.LocalAlloc(0, 65536))
                self.put(slot + 4, 65536)
            assert self.word(slot + 4) == 65536
            self.put(dest, self.word(slot))
            self.cpu.mem_write(self.word(slot), data.ljust(65536, b'\xff'))
            return len(data)
        self.put(dest, PACKET)
        # Overwrite the previous packet before permitting the worker to run.
        self.cpu.mem_write(PACKET, data.ljust(65536, b'\xff'))
        return len(data)

    def dispatch(self, cpu, address, size, data):
        super().dispatch(cpu, address, size, data)
        if self.switch:
            cpu.emu_stop()

    def check_exchange_guard(self):
        # Linked exchange_media must leave both owners unchanged on rejection.
        slot = self.rx + 0x132d4
        spare = WIRE + 64
        for offset, value, length in ((-12, 1, 10), (-8, 10, 10), (4, 9, 10),
                                      (0, PACKET + 8, 10), (8, PACKET, 10), (12, 10, 10)):
            self.put(slot, PACKET)
            self.put(slot + 4, 100)
            dest = slot + offset if offset < 8 else spare + offset - 8
            self.put(dest, value)
            saved = [bytes(self.cpu.mem_read(p, 8)) for p in (slot, spare)]
            assert not self.call('exchange_media', WIRE + 32, PACKET, length, spare, spare + 4)
            assert saved == [bytes(self.cpu.mem_read(p, 8)) for p in (slot, spare)]
            self.put(dest, 0)
        self.put(slot, 0)
        self.put(slot + 4, 0)

    def run_session(self):
        if self.rx:
            self.check_exchange_guard()
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_LR, MARK)
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        cpu.reg_write(UC_ARM_REG_PC, self.base + self.functions['i30_projection_video'])
        cpu.reg_write(UC_ARM_REG_R0, WIRE)
        cpu.reg_write(UC_ARM_REG_R0 + 1, WINDOW)
        self.put(STACK + 12, RAM + 0x1800)
        for _ in range(40):
            self.switch = False
            cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC), MARK, timeout=self.timeout_us)
            if not self.switch:
                assert cpu.reg_read(UC_ARM_REG_PC) == MARK
                if not self.worker:
                    assert cpu.reg_read(UC_ARM_REG_R0) == 1
                    break
                self.exited = True
            self.worker = not self.worker
            if self.worker:
                self.owner = cpu.context_save()
                if isinstance(self.task, tuple):
                    entry, arg = self.task
                    cpu.reg_write(UC_ARM_REG_R0, arg)
                    cpu.reg_write(UC_ARM_REG_PC, entry)
                    cpu.reg_write(UC_ARM_REG_LR, MARK)
                    cpu.reg_write(UC_ARM_REG_SP, RAM + 0x9000)
                else:
                    cpu.context_restore(self.task)
            else:
                self.task = cpu.context_save()
                cpu.context_restore(self.owner)
        else:
            raise AssertionError('Too many task switches')
        if self.rx:
            slot = self.word(self.rx + 0x132d4)
            if slot:
                self.LocalFree(slot)
            self.LocalFree(self.rx)
        assert not self.allocations and not self.queue
        expected = [] if self.scenario == 'reference' else ['I30AA.GD13MY.061.USB.RenderPending']
        assert [v[2] for v in self.live.values()] == expected
        if self.scenario == 'shutdown':
            assert not self.log
        elif self.scenario == 'late_revoke':
            assert self.log == ['paint', 'ack'], self.log
        elif self.scenario == 'revoked':
            assert self.log == ['ack'] and not self.frames
        else:
            assert self.log.count('ack') == self.log.count('pong') == 4
            assert self.log.count('first') == 1
            assert sha256(b''.join(self.frames)).hexdigest() == '084cb47ef1dfb7a4cd5787e7207771292bad0bee094e035b2f280aa453314da8'
            sync = self.scenario in ('fallback', 'noevent', 'reference')
            pattern = ['paint', 'ack', 'pong', 'focus'] if sync else ['pong', 'focus', 'paint', 'ack']
            assert [e for e in self.log if e != 'first'] == pattern * 4
        print(self.scenario, self.log)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('--rom-exports', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, help='Run the original synchronous RC3 as a control')
    options = parser.parse_args()
    emulate_ce_usb.FORMAT = options.rom_exports.resolve(strict=True)
    if not __debug__:
        raise ValueError('Assertions are required')
    packets, _ = fixture(800, 480, 'baseline', 30, 1500)
    if options.baseline:
        Session(options.baseline, 'reference', packets).run_session()
    for case in ('shutdown', 'revoked', 'late_revoke', 'normal', 'burst', 'fallback', 'noevent'):
        Session(options.build, case, packets).run_session()
