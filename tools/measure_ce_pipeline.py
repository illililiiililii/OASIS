"""Run a transient, authenticated USB/AA motion fixture against linked CE DLLs.

Unicorn alternates the owner and a single worker at the ready event. This
isolates the cost of handoff, not WinCE scheduler latency or LCD completion.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import ssl
import struct
import sys
from time import perf_counter_ns

from unicorn import UC_HOOK_CODE, UC_HOOK_BLOCK
from unicorn.arm_const import UC_ARM_REG_LR as LR, UC_ARM_REG_SP as SP, UC_ARM_REG_PC as PC, UC_ARM_REG_R0 as R0

import emulate_ce_usb as ce
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from i30_receiver.mock import test_identity

THREAD = 0x5100
STAGES = ('br_ssl_engine_recvrec_ack', 'receive_media', 'secure_read', 'read_link', 'write_link', 'send_media',
          'h264bsdDecode', 'i30_bgra_blocks', 'i30_video_push', 'poll_projection')


class Bench(ce.NativeUsbStress):
    instruction_limit = 0

    def __init__(self, path, files, peer, frames, count, usb_unavailable):
        super().__init__(path, files, peer, frames, fps=30, motion=True, empty_receive="pending")
        self.focus_probe = False
        self.control_order = []
        self.short_reads = 0
        self.fragment = False
        self.video_reads = Counter()
        self.slots = Counter()
        self.count = count
        self.log = bytearray()
        self.pixels = sha256()
        self.handles = {}
        self.next_event = THREAD + 1
        self.task = self.resume = self.ready = None
        self.exited = self.worker = False
        self.cpu.mem_map(0x61000000, 65536)
        self.stats = Counter()
        # Fixture uses one credit: attribute hook entry to the current ACK index.
        # This is host hook time, not WinCE CPU time or a real display completion.
        self.frame_stats = [Counter() for _ in frames]
        self.stack = [[], []]
        self.returns = set()
        abi = json.loads(path.with_name('abi.json').read_text())[path.name]
        assert abi['sha256'] == sha256(path.read_bytes()).hexdigest()
        self.screen_only = abi.get('bt_screen_only', False)
        self.usb_unavailable = usb_unavailable
        self.bt_mic_format = False
        self.playback_queries = self.capture_queries = 0
        if self.screen_only or usb_unavailable:
            self.optional_channels.remove(4)
        self.rvas = abi['video_function_rvas']
        for name in STAGES:
            addr = self.base + self.rvas[name]
            self.cpu.hook_add(UC_HOOK_CODE, self.enter, name, begin=addr, end=addr)

        # Install return hooks before the first translation (RC4 and RC5
        # may enter through a function pointer). ARM BL, BLX register and MOV LR,PC / BX.
        targets = {self.base + self.rvas[k] for k in STAGES}
        for section in self.pe.sections:
            if not section.Characteristics & 0x20000000:
                continue
            code = section.get_data()
            for offset in range(0, len(code) - 3, 4):
                ins, = struct.unpack_from('<I', code, offset)
                addr = self.base + section.VirtualAddress + offset
                disp = (((ins & 0xffffff) ^ 0x800000) - 0x800000) * 4
                direct = ins & 0x0f000000 == 0x0b000000 and addr + 8 + disp in targets
                indirect = ins & 0x0ffffff0 == 0x012fff30
                if direct or indirect or code[offset-4:offset] == bytes.fromhex("0fe0a0e1"):
                    self.returns.add(addr + 4)
                    self.cpu.hook_add(UC_HOOK_CODE, self.leave, begin=addr+4, end=addr+4)

        if count:
            self.block_hook = self.cpu.hook_add(UC_HOOK_BLOCK, self.block,
                                                begin=self.base, end=self.base + self.pe.OPTIONAL_HEADER.SizeOfImage - 1)

    def waveInOpen(self, *args):
        self.capture_queries += 1
        assert not self.screen_only or self.usb_unavailable
        # Base fixture verifies WAVE_FORMAT_QUERY, mapper and exact PCM format.
        result = super().waveInOpen(*args)
        return 0 if self.bt_mic_format else result

    def waveOutOpen(self, handle, device, fmt, callback, instance, flags, *_):
        assert self.usb_unavailable, 'Stock Bluetooth must not open or probe WaveOut'
        assert (handle, device, callback, instance, flags) == (0, 0xffffffff, 0, 0, 1)
        self.playback_queries += 1
        return 32

    def bulk(self, pipe, callback, context, flag, size, data, pa):
        if flag & 0x80 and self.started_video and self.video_acks < len(self.frames):
            self.video_reads[size] += 1
            if self.fragment and size > 512 and len(self.pending) >= 513:
                assert flag == 0x380 and size <= self.max_read
                # Complete a large request at a short packet boundary.
                self.short_reads += 1
                self.cpu.mem_write(data, bytes(self.pending[:513]))
                del self.pending[:513]
                return self.issue(513)
        return super().bulk(pipe, callback, context, flag, size, data, pa)

    def send_video(self, index):
        if self.count and index == 1:
            self.cpu.hook_del(self.block_hook)
        super().send_video(index)
        if self.focus_probe:
            self.service_frame(b'\x00\x12\x08\x01')

    def dispatch_secure(self, channel, flags, message):
        if self.focus_probe and self.started_video and channel == 0 and message[:2] == b'\x00\x13':
            assert message == b'\x00\x13\x08\x03\x10\x00'
            self.control_order.append((self.video_acks, self.projected))
            # A deliberately delayed worker can run after control transmission.
            if self.task:
                assert self.handles[self.ready][1]
                self.cpu.emu_stop()
            return
        super().dispatch_secure(channel, flags, message)

    def block(self, cpu, address, size, user):
        # ARM state, count translated slots, including condition-failed ones.
        if not self.started_video or self.video_acks:
            return
        assert size % 4 == 0
        stack = self.stack[self.worker]
        self.slots[stack[-1][1] if stack else 'other'] += size // 4

    def enter(self, cpu, address, size, name):
        if not self.started_video or self.video_acks >= len(self.frames):
            return
        ret = cpu.reg_read(LR)
        if ret not in self.returns:
            self.returns.add(ret)
            cpu.hook_add(UC_HOOK_CODE, self.leave, begin=ret, end=ret)

        self.stack[self.worker].append([ret, name, perf_counter_ns(), 0, self.video_acks])

    def leave(self, cpu, address, size, user):
        stack = self.stack[self.worker]
        while stack and stack[-1][0] == address:
            _, name, start, children, frame_index = stack.pop()
            elapsed = perf_counter_ns() - start
            self.stats[name] += elapsed - children
            self.stats[name + '_calls'] += 1
            self.frame_stats[frame_index][name] += elapsed - children
            self.frame_stats[frame_index][name + '_calls'] += 1
            if stack:
                stack[-1][3] += elapsed

    def StretchDIBits(self, dc, x, y, width, *_):
        bits = self.word(self.cpu.reg_read(SP) + 20)
        self.pixels.update(self.cpu.mem_read(bits, 800*480*4))
        return super().StretchDIBits(dc, x, y, width)

    def GetFileAttributesW(self, path, *_):
        if self.usb_unavailable and self.text(path) == r'\DiskA3\i30-aa-usb-audio.opt':
            return 0x80
        if self.text(path) == r'\DiskA3\i30-aa-diagnostics.opt':
            return 0x80
        return super().GetFileAttributesW(path)

    def CreateFileW(self, name, *args):
        if self.text(name) == r'\DiskA3\i30-aa-diagnostics.log':
            assert not self.worker
            return 0x9002
        return super().CreateFileW(name, *args)

    def SetFilePointer(self, handle, *_):
        assert handle == 0x9002
        return len(self.log)

    def WriteFile(self, handle, data, n, written, *_):
        assert not self.worker and handle == 0x9002 and len(self.log) + n <= 131072
        self.log.extend(self.cpu.mem_read(data, n))
        self.put(written, n)
        return 1

    def GetIdleTime(self, *_):
        return 0xffffffff

    def GlobalMemoryStatus(self, addr, *_):
        return 0

    def CreateEventW(self, attrs, manual, initial, name, *_):
        if name and not self.text(name).endswith('.RenderPending'):
            return super().CreateEventW(attrs, manual, initial, name)
        h = self.next_event
        self.next_event += 1
        self.handles[h] = [manual, initial, bool(name)]
        if not manual and self.ready is None:
            self.ready = h
        return h

    def CreateThread(self, security, stack, entry, arg, flags, tid, *_):
        assert entry == self.base + self.rvas['video_worker'] and not self.task
        self.task = (entry, arg)
        return THREAD

    def EventModify(self, h, op, *_):
        if h not in self.handles:
            return super().EventModify(h, op)
        assert op in (2, 3)
        self.handles[h][1] = op == 3
        if h == self.ready and op == 3:
            assert self.task and not self.worker
            if not self.focus_probe or self.video_acks == len(self.frames):
                self.cpu.emu_stop()
        return 1

    def WaitForSingleObject(self, h, timeout, *_):
        if h == THREAD:
            return 0 if self.exited else 258
        if h not in self.handles:
            return super().WaitForSingleObject(h, timeout)
        manual, signaled, _ = self.handles[h]
        if signaled:
            if not manual:
                self.handles[h][1] = False
            return 0
        if self.worker and timeout:
            assert h == self.ready
            self.cpu.emu_stop()
            return None
        return 258

    def CloseHandle(self, h, *_):
        if h == THREAD:
            assert self.exited
        elif h in self.handles:
            del self.handles[h]
        else:
            return super().CloseHandle(h)
        return 1

    def run(self, rva, args=()):
        cpu = self.cpu
        cpu.reg_write(LR, ce.MARK)
        cpu.reg_write(SP, ce.STACK)
        for i, value in enumerate(args):
            if i < 4:
                cpu.reg_write(R0 + i, value)
            else:
                self.put(ce.STACK + (i-4)*4, value)
        cpu.reg_write(PC, self.base + rva)
        for _ in range(len(self.frames) + 4):
            cpu.emu_start(cpu.reg_read(PC), ce.MARK, timeout=90_000_000)
            if cpu.reg_read(PC) == ce.MARK:
                return cpu.reg_read(R0)
            assert self.task and self.handles[self.ready][1]
            before = perf_counter_ns()
            owner = cpu.context_save()
            self.worker = True
            if self.resume:
                cpu.context_restore(self.resume)
            else:
                entry, arg = self.task
                cpu.reg_write(SP, 0x6100fff0)
                cpu.reg_write(LR, ce.MARK)
                cpu.reg_write(R0, arg)
                cpu.reg_write(PC, entry)
            start = perf_counter_ns()
            cpu.emu_start(cpu.reg_read(PC), ce.MARK, timeout=90_000_000)
            end = perf_counter_ns()
            self.exited = cpu.reg_read(PC) == ce.MARK
            assert self.exited or self.hooks[cpu.reg_read(PC)] == 'WaitForSingleObject'
            self.resume = cpu.context_save()
            self.worker = False
            cpu.context_restore(owner)
            switch = perf_counter_ns() - before
            self.stats['context_stub'] += switch - (end - start)
            if self.stack[0]:
                self.stack[0][-1][3] += switch
        raise RuntimeError('Handoff limit')


def measure(dll, files, peer, frames, count, fragment, usb_unavailable, focus_probe, bt_mic_format=False):
    guest = Bench(dll, files, peer, frames, count, usb_unavailable)
    if bt_mic_format:
        assert not usb_unavailable and not guest.screen_only and 4 in guest.optional_channels
        guest.bt_mic_format = True
        guest.optional_channels.append(5)
    guest.fragment = fragment
    guest.focus_probe = focus_probe
    guest.attach()
    if fragment and guest.max_read > 512:
        assert guest.short_reads > 0
    assert guest.authenticated and guest.closed_gracefully and guest.input_bound
    assert guest.video_acks == guest.projected == len(frames)
    if focus_probe:
        offset = 0 if guest.task else 1
        assert guest.control_order == [(i+offset, i+offset) for i in range(len(frames))], guest.control_order
    if usb_unavailable:
        assert guest.playback_queries == guest.capture_queries == 1
    if bt_mic_format:
        assert guest.playback_queries == 0 and guest.capture_queries == 1
    assert guest.audio_focus_denied
    assert [event[:3] for event in guest.touch_reports] == list(guest.gesture)
    assert not guest.allocations and not any(guest.stack)
    assert all(record[2] for record in guest.handles.values())
    assert bool(guest.task) == guest.exited
    from summarize_gd13my_field_log import summarize
    report = summarize(bytes(guest.log))
    assert report['frames_presented'] == len(frames) and not report['malformed_lines']
    if guest.exited and json.loads(dll.with_name('abi.json').read_bytes())[dll.name].get('field_accel_detail'):
        assert report['decode_calls'] == guest.stats['h264bsdDecode_calls'] > 0
    if count:
        assert all(guest.slots[key] for key in ('read_link','br_ssl_engine_recvrec_ack','h264bsdDecode','i30_bgra_blocks'))
        return dict(dll=sha256(dll.read_bytes()).hexdigest(), pixels=guest.pixels.hexdigest(),
                    first_frame_arm_slots=dict(guest.slots))
    return dict(diagnostics=report['decode_calls'], dll=sha256(dll.read_bytes()).hexdigest(), worker=guest.exited,
                ack_and_paint_at_focus=guest.control_order,
                services=[channel.id for channel in guest.services.channels],
                playback_queries=guest.playback_queries, capture_queries=guest.capture_queries, touches=len(guest.touch_reports),
                pixels=guest.pixels.hexdigest(), frames=guest.projected, peak=guest.peak_bytes, ack_ms=guest.frame_times,
                video_read_requests=dict(guest.video_reads), short_reads=guest.short_reads,
                host_wall_ns_excluding_nested_stages=dict(guest.stats),
                fixture_frame_host_ns=[dict(row) for row in guest.frame_stats],
                gdi_stub_ms=[1000 * v for v in guest.blit_times],
                field_log=bytes(guest.log).decode('ascii') if json.loads(
                    dll.with_name('abi.json').read_bytes())[dll.name].get('pipeline_trace') else None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom-exports', type=Path, required=True)
    parser.add_argument('--openssl', type=Path, required=True)
    parser.add_argument('--usb-unavailable', action='store_true', help='Select USB sound with both formats unavailable')
    parser.add_argument('--bt-mic-format', action='store_true',
                        help='Check stock Bluetooth discovery with supported mic format, without capturing PCM')
    parser.add_argument('--focus-probe', action='store_true',
                        help='Request focus behind each video message, scheduling the worker after the reply')
    parser.add_argument('--fragment', action='store_true', help='Inject 513-byte short batch completions')
    parser.add_argument('--count', action='store_true', help='Count translated ARM slots on first frame instead of timing')
    parser.add_argument('builds', type=Path, nargs='+')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Requires assertions')
    ce.FORMAT = args.rom_exports
    frames = [f for f, _ in ce.stress_frames(30, 12, motion=True)]
    with test_identity(args.openssl) as (cert, key, peer):
        pem = cert.read_bytes()
        pin = sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
        files = {'i30-aare.opt': b'1\n', 'i30-aare-ca.pem': pem, 'i30-aare-client.pem': pem,
                 'i30-aare-client-key.pem': key.read_bytes(), 'i30-aare-peer-sha256.txt': pin + b'\r\n'}
        runs = [measure(b/'i30usb.dll', files, peer, frames, args.count, args.fragment, args.usb_unavailable,
                        args.focus_probe, args.bt_mic_format) for b in args.builds]
        assert len({item['pixels'] for item in runs}) == 1
        print(json.dumps(dict(input=sha256(b''.join(frames)).hexdigest(), sizes=list(map(len, frames)),
                              runs=runs)))
