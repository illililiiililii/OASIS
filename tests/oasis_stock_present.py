"""Replay offline stock UYVY bytes and reply fields into the known-stream CE DLL."""
import argparse
import json
import sys
import tempfile
from pathlib import Path
from hashlib import sha256

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import emulate_ce_usb
from oasis_stock_core import run
from verify_ce_vid1_known_stream import Snapshot, fixture, planar_bytes, decoder, av
from verify_ce_vid1_video import Vid1, DECODE, OUTPUT


def verify(args):
    abi = json.loads((args.build/'abi.json').read_bytes())['i30usb.dll']
    if not __debug__ or not abi['vid1_known_stream'] or abi.get('device_build'):
        raise ValueError('bench only')
    assert sha256((args.build/'i30usb.dll').read_bytes()).hexdigest() == abi['sha256']
    packets, _ = fixture(800, 480, 'baseline', 30, 1500)
    with tempfile.TemporaryDirectory() as temp:
        stream = Path(temp)/'fixture.264'
        stream.write_bytes(b''.join(packets))
        args.stream = args.dump = stream
        result = run(args)
        assert not result['faults'] and result['arm_result'] == 1
        replies = result['vid']['responses']
        packed = [stream.with_suffix(f'.{i+1}.uyvy').read_bytes() for i in range(4)]
        assert result['frames'][0]['black']
        for row in result['frames'][1:]:
            assert row['y_errors'] == row['uv_errors'] == 0

    class Replay(Snapshot):
        def DeviceIoControl(self, handle, command, request, size, output, out_size, actual):
            # Skip StreamProbe's software replacement for the VID1 output.
            ok = Vid1.DeviceIoControl(self, handle, command, request, size, output, out_size, actual)
            if command == DECODE:
                index = self.decodes-1
                assert self.expected == packets[index]
                r = replies[index]
                self.put(request+4, r['status'])
                self.put(request+0x38, r['consumed'])
                self.put(request+0x3c, r['flag'])
                self.cpu.mem_write(OUTPUT, packed[index])
                if index == 2 and self.mode == 'old':
                    self.cpu.mem_write(OUTPUT, packed[1])
                if index == 1 and self.mode == 'short':
                    self.put(request+0x38, r['consumed']-1)
                self.put(output, r['io'][1])
                return r['io'][0]
            return ok

    ref = decoder()
    planar = [planar_bytes(ref.decode(av.Packet(p))[0]) for p in packets]
    for mode, end in [('stock', 4), ('old', 2), ('short', 1)]:
        probe = Replay(args.build, mode)
        handle = probe.open_decoder()
        actual = probe.play(handle, packets)
        assert actual == planar[:1]+packed[1:end]+planar[end:], (mode, list(map(len,actual)))
        probe.close(handle)
        if end == 4:
            probe.clean()
        else:
            assert probe.claim_open and probe.buffers and not probe.allocations
        print(mode, list(map(len, actual)), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    for arg in ('--bridge', '--lib', '--rom-exports'):
        parser.add_argument(arg, type=Path, required=True)
    parser.set_defaults(model=True, low=True, explore=True, width=800, height=480, frames=4,
                        query=True, follow=True, request=None, pa=0x60100000, cycles=160000000)
    args = parser.parse_args()
    emulate_ce_usb.FORMAT = args.rom_exports.resolve(strict=True)
    verify(args)

