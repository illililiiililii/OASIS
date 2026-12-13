"""Replay identical H.264 packets in linked RC2/RC3 USB DLLs, with GDI captured at its ABI.

Unicorn executes the real decode and conversion routines. The sink reads memory
for verification only. Neither driver latency nor LCD completion is measured.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from struct import unpack
from time import perf_counter_ns, thread_time_ns

import av
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

import emulate_ce_usb
from verify_ce_vid1_matrix import StreamProbe, decoder, fixture, planar_bytes, uyvy_bytes
from verify_ce_vid1_video import Vid1, ALLOC, INIT, DECODE

W, H = 800, 480
DLLS = {
    'rc4': ('0acbd24935e14ca9aa941a1229099b9404b41668c3f43abeeff49ecaa7fc7936', 'i30_bgra_blocks'),
    'rc5': ('7f5adec6d25d45ad926c5cf96465a1a44895dd56da7a62deb191aa28431e96d2', 'i30_bgra_blocks'),
    'rc2': ('705b7a19607718f7417948f95e6d580c6863f3656f7bd55ad5067b3cb0d4cafa', 'h264bsdConvertToBGRA'),
    'rc3': ('48a51f126a27b0cfef2b45ebfcdec41fbe39a22e897c552432d7516631bb02fa', 'i30_bgra_blocks'),
}


class SoftwareProbe(StreamProbe):
    """Time function boundaries on the calling thread without per-instruction callbacks."""
    # Keep Vid1's 20s wall timeout. A per-instruction count hook biases these timings.
    instruction_limit = 0

    def __init__(self, build, name):
        digest, conversion = DLLS[name]
        if sha256((build / 'i30usb.dll').read_bytes()).hexdigest() != digest:
            raise ValueError(f'Unexpected {name} DLL')
        super().__init__(build, 'software-selected', W, H)
        self.returns = set()
        self.active = None
        for symbol, stage in [('h264bsdDecode', 'decode'), (conversion, 'bgra')]:
            address = self.base + self.functions[symbol]
            self.cpu.hook_add(UC_HOOK_CODE, self.enter, stage, begin=address, end=address)

    def enter(self, cpu, address, size, stage):
        assert self.active is None
        lr = cpu.reg_read(UC_ARM_REG_LR)
        if lr not in self.returns:
            cpu.hook_add(UC_HOOK_CODE, self.leave, begin=lr, end=lr)
            self.returns.add(lr)
        self.active = (lr, stage, thread_time_ns(), perf_counter_ns())

    def leave(self, cpu, address, size, user):
        wall_end, end = perf_counter_ns(), thread_time_ns()
        if self.active and address == self.active[0]:
            _, stage, start, wall_start = self.active
            self.samples[stage].append(end - start)
            self.samples[stage + '_wall'].append(wall_end - wall_start)
            self.active = None

    def planar(self, context, geometry, data, *_):
        assert context == 1 and unpack('<6I', self.cpu.mem_read(geometry, 24)) == (W, H, 0, 0, W, H)
        self.planes.append(bytes(self.cpu.mem_read(data, W * H * 3 // 2)))
        return 0  # No DirectDraw provider. Continue into the normal GDI path.

    def StretchDIBits(self, dc, x, y, w, *_):
        args = unpack('<9I', self.cpu.mem_read(self.cpu.reg_read(UC_ARM_REG_SP), 36))
        height, left, top, sw, sh, pixels, info, usage, rop = args
        assert (dc, x, y, w, height, left, top, sw, sh, usage, rop) == (2, 0, 0, W, H, 0, 0, W, H, 0, 0xcc0020)
        assert unpack('<IiiHH', self.cpu.mem_read(info, 16)) == (40, W, -H, 1, 32)
        self.bgra.append(bytes(self.cpu.mem_read(pixels, W * H * 4)))
        return H

    def replay(self, packets, reference):
        heap_start = self.heap_next
        handle = self.open_decoder()
        assert handle
        rows = []
        for packet, expected in zip(packets, reference, strict=True):
            self.planes, self.bgra = [], []
            self.samples = {k: [] for k in ('decode', 'bgra', 'decode_wall', 'bgra_wall')}
            assert self.send(handle, packet) == 1
            assert self.active is None and self.samples['decode'] and len(self.samples['bgra']) == 1
            assert self.planes == [expected] and len(self.bgra) == 1
            assert self.bgra[0][3::4] == bytes([255]) * W * H
            rows.append({**{k: sum(v) for k, v in self.samples.items()},
                         'decode_calls': len(self.samples['decode']), 'snapshot': self.bgra[0]})
        self.call('i30_video_close', handle)
        assert not (self.allocations or self.buffers or self.claim_open or self.device_open or self.decodes)
        # Vid1's fake heap uses a 32 MiB bump pointer. Reuse only after clean teardown.
        self.cpu.mem_write(heap_start, bytes(self.heap_next - heap_start))
        self.heap_next = heap_start
        return rows


class FailureProbe(StreamProbe):
    """Do not synthesize any new UYVY pixels when VID1 reports a failure."""
    def DeviceIoControl(self, handle, command, *args):
        if command == DECODE and self.decodes == 1:
            return Vid1.DeviceIoControl(self, handle, command, *args)
        return super().DeviceIoControl(handle, command, *args)


def verify_replay(build, packets, frames):
    # One mock VID1 frame followed by a failed P frame and its dependents.
    first, = decoder().decode(av.Packet(packets[0]))
    expected = [uyvy_bytes(first), *frames[1:]]
    for mode in ('second-decode-fails', 'second-status-fails'):
        probe = FailureProbe(build, mode, W, H)
        handle = probe.open_decoder()
        assert handle
        for packet in packets:
            assert probe.send(handle, packet) == 1
        probe.call('i30_video_close', handle)
        calls = [ev for ev in probe.events if isinstance(ev, int)]
        assert calls == [ALLOC, ALLOC, INIT, DECODE, DECODE]
        assert probe.outputs == expected and len(probe.windows) == 3
        # No driver completion proof. Deliberately retain both DMA buffers.
        assert not probe.allocations and len(probe.buffers) == 2 and probe.claim_open and probe.device_open
        retry = probe.open_decoder()
        assert retry and probe.send(retry, packets[0]) == 1
        probe.call('i30_video_close', retry)
        assert probe.outputs == [*expected, frames[0]] and not probe.allocations
        assert [ev for ev in probe.events if isinstance(ev, int)] == calls
        assert len(probe.buffers) == 2 and probe.claim_open and probe.device_open


def measure(before, after, repeats, rc5=False):
    if not __debug__ or not 1 <= repeats <= 20:
        raise ValueError('Require assertions and 1..20 rounds')
    packets, _ = fixture(W, H, 'baseline', 30, 1500)
    codec = decoder()
    frames = [planar_bytes(frame) for packet in packets for frame in codec.decode(av.Packet(packet))]
    assert not codec.decode(None) and len(frames) == len(set(frames)) == 4
    old, new = ('rc4', 'rc5') if rc5 else ('rc2', 'rc3')
    probes = {old: SoftwareProbe(before, old), new: SoftwareProbe(after, new)}
    report = {'stream_sha256': sha256(b''.join(packets)).hexdigest(), 'physical_output': False}
    assert report['stream_sha256'] == 'bec898abb65eb361a708c4eca942863b6c6664d99d827a4585adfa874d1cadcf'
    reference = None
    for index in range(repeats + 1):
        for key in (reversed(probes) if index % 2 else probes):
            probe = probes[key]
            rows = probe.replay(packets, frames)
            snapshots = [row.pop('snapshot') for row in rows]
            if reference is None:
                reference = snapshots
                report['bgra_sha256'] = sha256(b''.join(snapshots)).hexdigest()
            assert snapshots == reference
            if index:
                report.setdefault(key, {'dll_sha256': DLLS[key][0], 'runs_ns': []})['runs_ns'].append(rows)
    for key in probes:
        rounds = report[key]['runs_ns']
        report[key]['median_per_frame_ms'] = {
            stage: median(sum(row[stage] for row in trial) / len(trial) for trial in rounds) / 1e6
            for stage in ('decode', 'bgra', 'decode_wall', 'bgra_wall')}
    verify_replay(after, packets, frames)
    report[new]['mock_vid1_failure_replay'] = True
    return report


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('before', type=Path)
    cli.add_argument('after', type=Path)
    cli.add_argument('--rc5', action='store_true', help='Use pinned RC4 and RC5 instead of RC2 and RC3')
    cli.add_argument('--rom-exports', type=Path, required=True)
    cli.add_argument('--rounds', type=int, default=6)
    cli.add_argument('--cpu', type=int, help='Pin only the test process to this logical CPU')
    options = cli.parse_args()
    if options.cpu is not None:
        import psutil
        worker = psutil.Process()
        worker.cpu_affinity([options.cpu])
        assert worker.cpu_affinity() == [options.cpu]
    emulate_ce_usb.FORMAT = options.rom_exports.resolve(strict=True)
    result = measure(options.before, options.after, options.rounds, options.rc5)
    result['logical_cpu'] = options.cpu
    print(json.dumps(result, indent=2))
