"""Isolated RC4 ARM tests for VID1 output freshness and DMA ownership.

Uses a mocked CE device with FFmpeg output. No hardware or WinCE guest access.
"""
import argparse
from hashlib import sha256
from pathlib import Path

import av

import emulate_ce_usb
from verify_ce_vid1_matrix import StreamProbe, decoder, fixture, planar_bytes, uyvy_bytes
from verify_ce_vid1_video import ALLOC, INIT, DECODE, CLEANUP, FREE, INPUT, OUTPUT

RC4 = '0acbd24935e14ca9aa941a1229099b9404b41668c3f43abeeff49ecaa7fc7936'
WIDTH, HEIGHT = 800, 480
ONE_SESSION = [ALLOC, ALLOC, INIT, DECODE, DECODE, DECODE, DECODE, CLEANUP, FREE, FREE]


class Probe(StreamProbe):
    def __init__(self, build, case):
        super().__init__(build, case, WIDTH, HEIGHT)
        self.frees = []
        self.stale = None

    def DeviceIoControl(self, handle, command, request, size, output, out_size, actual):
        if command == INIT:
            self.codec = decoder()
        if command == FREE:
            self.frees.append(self.word(request))
            if self.mode == 'partial-free' and self.frees == [OUTPUT, INPUT]:
                assert self.buffers == [INPUT] and self.device_open and self.claim_open
                self.events.append(FREE)
                return 0  # Leave the surviving allocation mapped and owned.
        stale = command == DECODE and self.decodes == 1 and self.mode == 'stale-second'
        if stale:
            self.stale = bytes(self.cpu.mem_read(OUTPUT, WIDTH * HEIGHT * 2))
        result = super().DeviceIoControl(handle, command, request, size, output, out_size, actual)
        if stale:
            assert result == 1 and self.word(output) == 0 and self.word(request + 4) == 0x65
            assert self.word(request + 0x74) == 3 and self.word(request + 0x18c) == 0
            assert bytes(self.cpu.mem_read(OUTPUT, len(self.stale))) != self.stale
            self.cpu.mem_write(OUTPUT, self.stale)
        return result

    def commands(self):
        return [ev for ev in self.events if isinstance(ev, int)]

    def play(self, handle, packets):
        start = len(self.outputs)
        for packet in packets:
            assert self.send(handle, packet) == 1
        return self.outputs[start:]

    def close(self, handle):
        self.call('i30_video_close', handle)

    def clean(self):
        assert not (self.claim_open or self.device_open or self.buffers or self.allocations)


def verify(build):
    if not __debug__ or sha256((build / 'i30usb.dll').read_bytes()).hexdigest() != RC4:
        raise ValueError('Expected RC4 release i30usb and assertions enabled')
    packets, _ = fixture(WIDTH, HEIGHT, 'baseline', 30, 1500)
    assert sha256(b''.join(packets)).hexdigest() == 'bec898abb65eb361a708c4eca942863b6c6664d99d827a4585adfa874d1cadcf'
    reference = decoder()
    frames = [frame for packet in packets for frame in reference.decode(av.Packet(packet))]
    packed = [uyvy_bytes(frame) for frame in frames]
    planar = [planar_bytes(frame) for frame in frames]
    assert not reference.decode(None) and len(set(packed)) == len(set(planar)) == len(packets) == 4

    # Two decoder objects share one modeled claim. B remains software-only
    # even if A closes mid-GOP. A fresh session C can reclaim a clean device.
    p = Probe(build, 'contention')
    a, b = p.open_decoder(), p.open_decoder()
    assert a and b and a != b
    assert p.play(a, packets[:1]) == packed[:1]
    assert p.play(b, packets[:1]) == planar[:1]
    assert p.play(a, packets[1:]) == packed[1:]
    p.close(a)
    assert not (p.claim_open or p.device_open or p.buffers)
    assert p.play(b, packets[1:]) == planar[1:]
    p.close(b)
    p.clean()
    assert p.commands() == ONE_SESSION and p.open_attempts == 1
    c = p.open_decoder()
    assert c and p.play(c, packets) == packed
    p.close(c)
    p.clean()
    assert p.commands() == ONE_SESSION * 2 and p.frees == [OUTPUT, INPUT] * 2 and p.open_attempts == 2
    print('A/mock, B/software while A active and after A closes, C/mock after clean reopen')

    p = Probe(build, 'partial-free')
    a = p.open_decoder()
    assert a and p.play(a, packets) == packed
    p.close(a)
    assert p.commands() == ONE_SESSION and p.frees == [OUTPUT, INPUT]
    for _ in range(2):
        assert p.buffers == [INPUT] and p.claim_open and p.device_open and not p.allocations
        b = p.open_decoder()
        assert b and p.play(b, packets) == planar
        p.close(b)
        assert p.commands() == ONE_SESSION and p.open_attempts == 1
    assert p.buffers == [INPUT] and p.claim_open and p.device_open and not p.allocations
    print('Failed input FREE after output FREE: one allocation quarantined, two software reopens, no retry')

    p = Probe(build, 'stale-second')
    a = p.open_decoder()
    assert a
    actual = p.play(a, packets)
    p.close(a)
    p.clean()
    assert p.commands() == ONE_SESSION
    # Characterize the blind spot. Never count this negative control as a pass for VID1.
    assert actual == [packed[0], packed[0], *packed[2:]]
    print('DETECTED stale output despite successful DECODE: mismatch at frame 2 only')
    print('expected', sha256(packed[1]).hexdigest())
    print('observed', sha256(actual[1]).hexdigest())


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('build', type=Path)
    cli.add_argument('--rom-exports', type=Path, required=True)
    args = cli.parse_args()
    emulate_ce_usb.FORMAT = args.rom_exports.resolve(strict=True)
    verify(args.build)
