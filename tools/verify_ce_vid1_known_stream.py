"""Four-frame ARM diagnostic. VID1 is a CPU substitute, never a DSP performance test."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

import av
import emulate_ce_usb
from verify_ce_rc4_vid1_ownership import Probe, WIDTH, HEIGHT, ONE_SESSION
from verify_ce_vid1_matrix import decoder, fixture, planar_bytes, uyvy_bytes
from verify_ce_vid1_video import DECODE, OUTPUT


class Torn(Probe):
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


def verify(build):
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
    healthy = Probe(build, 'clean')
    for _ in range(2):
        handle = healthy.open_decoder()
        assert healthy.play(handle, packets) == packed
        healthy.close(handle)
        healthy.clean()
    assert healthy.commands() == ONE_SESSION * 2
    print('Two clean sessions, 8 matching UYVY frames')
    for cls, mode, good in ((Probe, 'stale-second', 1), (Torn, 'old-row', 2)):
        probe = cls(build, mode)
        handle = probe.open_decoder()
        actual = probe.play(handle, packets)
        assert actual == packed[:good] + planar[good:]
        probe.close(handle)
        assert probe.claim_open and probe.device_open and probe.buffers and not probe.allocations
        calls = probe.commands()
        assert calls.count(DECODE) == good + 1
        handle = probe.open_decoder()
        assert probe.play(handle, packets) == planar
        probe.close(handle)
        assert probe.commands() == calls
        print(mode, 'suppressed, software replay and reopen matched, no additional IOCTL')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('--rom-exports', type=Path, required=True)
    args = parser.parse_args()
    emulate_ce_usb.FORMAT = args.rom_exports.resolve(strict=True)
    verify(args.build)
