"""Distinguish firmware constraints, rejected slices and emulated LCD scanout."""
from argparse import ArgumentParser, Namespace
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from oasis_stock_core import run
from ce_level16 import align, nal, reference, seed, ue
from sps15 import inspect


def check(options):
    with TemporaryDirectory() as temp:
        stream = Path(temp)/'test.264'
        opts = Namespace(model=True, explore=False, low=False, query=True,
                         bridge=options.bridge, lib=options.lib, pa=0x60100000,
                         request=None, follow=True, width=800, height=480, frames=4,
                         dump=None, cycles=160000000, stream=stream)
        stream.write_bytes(b''.join(p for p, _ in reference(2)))
        header = inspect(stream.read_bytes())
        assert run(opts)['faults'][0][:2] == ['0x83d8c7a8','0x1c40012']
        opts.explore = True
        assert run(opts)['faults'][0][:2] == ['0x83f08058','0xa']
        opts.low = True
        rejected = run(opts)
        assert not rejected['faults'] and len(rejected['frames']) == 1
        error = rejected['vid']['responses'][1]
        assert error['status'] == 0x76e and error['io'] == (1,1) and not error['consumed']
        print('I_PCM control rejected', error)
        # Same timing-free synthetic header. No SPS/Level rewriting.
        stream.write_bytes(b''.join(seed()) + b''.join(
            nal(0x41,align(ue(0)*3+format(n,'04b')+'000'+ue(0)+ue(1)+ue(1500)+'1'))
            for n in range(1,4)))
        assert inspect(stream.read_bytes()) == header
        skipped = run(opts)
        assert len(skipped['frames']) == 4
        assert all(not (f['uv_errors'] or f['y_errors']) for f in skipped['frames'][1:])
        print('same header, skipped macroblocks accepted')
        if options.stream:
            opts.stream = options.stream
            captures = []
            for plane in (1,2):
                opts.plane = plane
                result = run(opts)
                assert not result['faults'] and len(result['frames']) == 4
                assert 'lcd' not in result['frames'][0]
                captures.append([f['lcd'] for f in result['frames'][1:]])
            assert captures[0] == captures[1] and len(set(captures[0])) == 3
            print('both DSS models', captures[0])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    parser = ArgumentParser(description=__doc__)
    for name in ('--bridge', '--lib'):
        parser.add_argument(name, type=Path, required=True)
    parser.add_argument('--stream', type=Path)
    check(parser.parse_args())
