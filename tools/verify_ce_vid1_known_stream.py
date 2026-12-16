"""Four-frame ARM diagnostic. VID1 is a CPU substitute, never a DSP performance test."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

import av
import emulate_ce_usb
from verify_ce_rc4_vid1_ownership import Probe, WIDTH, HEIGHT, ONE_SESSION
from verify_ce_vid1_matrix import decoder, fixture, planar_bytes, uyvy_bytes
from verify_ce_vid1_video import INIT, DECODE, CLEANUP, INPUT, OUTPUT


class Snapshot(Probe):
    shared = False

    def packed(self, context, geometry, data, *_):
        from struct import unpack
        assert context == 1 and (data == OUTPUT) == self.shared
        assert unpack('<6I', self.cpu.mem_read(geometry, 24)) == (
            WIDTH, HEIGHT, 0, 0, WIDTH, HEIGHT)
        if self.mode == 'late' and len(self.outputs) == 1:
            self.cpu.mem_write(OUTPUT, self.outputs[0])
        self.outputs.append(bytes(self.cpu.mem_read(data, WIDTH * HEIGHT * 2)))
        return 1


class Redirected(Snapshot):
    def DeviceIoControl(self, handle, command, request, size, output, out_size, actual):
        result = super().DeviceIoControl(handle, command, request, size, output, out_size, actual)
        stage, offset, value = self.fault
        if command == stage:
            assert result and self.word(request + offset) != value
            self.put(request + offset, value)
        return result


class NoSnapshot(Snapshot):
    denied = False

    def HeapAlloc(self, heap, flags, size, *args):
        if size == WIDTH * HEIGHT * 2 and not self.denied:
            self.denied = True
            return 0
        return super().HeapAlloc(heap, flags, size, *args)


class FirstFill(Snapshot):
    """Model a successful first DECODE followed by the conditional .061 DSP fill."""
    injected = False

    def DeviceIoControl(self, handle, command, request, size, output, out_size, actual):
        result = super().DeviceIoControl(handle, command, request, size, output, out_size, actual)
        if command == DECODE and self.decodes == 1:
            assert result and self.word(output) == 0 and self.word(request + 4) in (0, 0x65)
            fill = (0x10801080).to_bytes(4, "little") * (WIDTH * HEIGHT // 2)
            assert self.cpu.mem_read(OUTPUT, len(fill)) != fill
            self.cpu.mem_write(OUTPUT, fill)
            self.injected = True
        return result


class OldSession(Snapshot):
    def DeviceIoControl(self, handle, command, request, size, output, out_size, actual):
        result = super().DeviceIoControl(handle, command, request, size, output, out_size, actual)
        if command == DECODE and len(self.outputs) == 4:
            assert result and self.word(output) == 0
            self.cpu.mem_write(OUTPUT, self.outputs[3])
        return result


class Torn(Snapshot):
    def DeviceIoControl(self, handle, command, request, size, output, out_size, actual):
        fault = command == DECODE and self.decodes == 2
        if fault:
            old = bytes(self.cpu.mem_read(OUTPUT + 1600, 1600))
        result = super().DeviceIoControl(handle, command, request, size, output, out_size, actual)
        if fault:
            assert result and self.word(output) == 0
            assert old != bytes(self.cpu.mem_read(OUTPUT + 1600, 1600))
            self.cpu.mem_write(OUTPUT + 1600, old)
        return result


def verify(build, control=None):
    abi = json.loads((build / 'abi.json').read_bytes())['i30usb.dll']
    if not __debug__ or not abi.get('vid1_known_stream') or abi.get('device_build'):
        raise ValueError('Requires the isolated fixture DLL and assertions')
    assert abi['sha256'] == sha256((build / 'i30usb.dll').read_bytes()).hexdigest()
    packets, _ = fixture(WIDTH, HEIGHT, 'baseline', 30, 1500)
    assert sha256(b''.join(packets)).hexdigest() == 'bec898abb65eb361a708c4eca942863b6c6664d99d827a4585adfa874d1cadcf'
    codec = decoder()
    frames = [f for p in packets for f in codec.decode(av.Packet(p))]
    packed = [uyvy_bytes(f) for f in frames]
    planar = [planar_bytes(f) for f in frames]
    assert len(set(packed)) == len(set(planar)) == len(packets) == 4
    if control:
        assert sha256((control / 'i30usb.dll').read_bytes()).hexdigest() == (
            'bce8915b3a707012dadb8fbc3ae1a25a5f003cab691a6dd4390bf06d5be620cc')
        old = Snapshot(control, 'late')
        old.shared = True
        handle = old.open_decoder()
        assert old.play(handle, packets) == [packed[0], packed[0], *packed[2:]]
        old.close(handle)
        old.clean()
        print('Control repeated frame 0 after late write')
    for fault in ((INIT, 0, 7), (INIT, 0x1c, 1616), (DECODE, 0x14, 816),
                  (DECODE, 0x24, 0), (DECODE, 0x2c, INPUT), (DECODE, 0x30, INPUT + 0x1000), (CLEANUP, 0x74, 4)):
        probe = Redirected(build, 'redirect')
        probe.fault = fault
        handle = probe.open_decoder()
        expected = packed if fault[0] == CLEANUP else planar
        assert probe.play(handle, packets[:1]) == expected[:1]
        probe.close(handle)
        assert probe.claim_open and probe.device_open and probe.buffers == [INPUT, OUTPUT]
        assert not probe.allocations and probe.commands() == (
            ONE_SESSION[:3] + ([] if fault[0] == INIT else [DECODE]) +
            ([CLEANUP] if fault[0] == CLEANUP else []))
    print('Redirected codec, pitch, surface, VA, PA and cleanup slot quarantined')
    limited = NoSnapshot(build, 'allocation')
    handle = limited.open_decoder()
    assert limited.play(handle, packets) == planar
    limited.close(handle)
    limited.clean()
    assert limited.denied and DECODE not in limited.commands()
    print('Snapshot allocation failure replayed in software before first DECODE')
    late = Snapshot(build, 'late')
    handle = late.open_decoder()
    assert late.play(handle, packets) == packed
    late.close(handle)
    late.clean()
    print('Late mapped write did not change presentation')
    healthy = Snapshot(build, 'clean')
    for _ in range(2):
        handle = healthy.open_decoder()
        assert healthy.play(handle, packets) == packed
        healthy.close(handle)
        healthy.clean()
    assert healthy.commands() == ONE_SESSION * 2
    print('Two clean sessions, 8 matching UYVY frames')
    for cls, mode, good in ((Snapshot, 'stale-second', 1), (Torn, 'old-row', 2),
                            (OldSession, 'previous-session', 0), (FirstFill, 'first-fill', 0)):
        probe = cls(build, mode)
        if cls is OldSession:
            handle = probe.open_decoder()
            assert probe.play(handle, packets) == packed
            probe.close(handle)
            probe.clean()
        handle = probe.open_decoder()
        actual = probe.play(handle, packets)
        if cls is FirstFill:
            assert probe.injected
        assert actual == packed[:good] + planar[good:]
        probe.close(handle)
        assert probe.claim_open and probe.device_open and probe.buffers and not probe.allocations
        calls = probe.commands()
        assert calls.count(DECODE) == good + 1 + (4 if cls is OldSession else 0)
        handle = probe.open_decoder()
        assert probe.play(handle, packets) == planar
        probe.close(handle)
        assert probe.commands() == calls
        print(mode, 'suppressed, software replay and reopen matched, no additional IOCTL')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('--rom-exports', type=Path, required=True)
    parser.add_argument('--control', type=Path)
    args = parser.parse_args()
    emulate_ce_usb.FORMAT = args.rom_exports.resolve(strict=True)
    verify(args.build, args.control)
