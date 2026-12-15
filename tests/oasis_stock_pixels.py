"""Offline .061 DSP pixel regression. Requires the experimental refill-8 interpreter."""
import argparse
import hashlib
import json
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from oasis_stock_core import run
from sps15 import packets


def exercise(args, stream, width, height, count, expected=None):
    opts = argparse.Namespace(bridge=args.bridge, lib=args.lib, pa=0x60100000,
                              cycles=40000000*count, request=None, follow=True, query=True,
                              model=True, low=True, explore=True, stream=stream, frames=count,
                              width=width, height=height, dump=None)
    result = run(opts)
    frames = result['frames']
    print(stream.name, result['reason'], result['cycles'], len(frames),
          result['faults'][:1], flush=True)
    assert not result['faults'] and result['arm_result'] == 1
    assert result['vid']['init'] == (1, 0)
    assert [c['tag'] for c in result['commands']] == [
        '0x4a00', '0x4b00', '0x4b01', '0x4802'] + ['0x4803']*count
    assert len(frames) == count
    for i, r in enumerate(result['vid']['responses']):
        assert r['io'] == (1, 0) and r['status'] == 0 and r['consumed'] == r['submitted'], r
        if stream.name.startswith('level'):
            assert r['flag'] == int(i % 30 == 0), (i, r)
    for i, f in enumerate(frames):
        assert all(f['internal_'+p+'_errors'] == 0 for p in 'yuv'), (i, f)
        if expected:
            assert f['i420_sha256'] == expected[i]
        if i == 0:
            assert f['black'], f
        else:
            assert not f['y_errors'] and not f['uv_errors'], (i, f)
    print('internal exact', count, 'packed exact after initial black', count-1, flush=True)


def main(args):
    if not __debug__:
        raise RuntimeError('checks require Python assertions')
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        if args.dmb:
            import av
            stream = root/'dmb.264'
            with av.open(str(args.dmb)) as source:
                stream.write_bytes(b''.join(bytes(p) for p in source.demux(video=0)))
            exercise(args, stream, 352, 240, args.dmb_count)
        if args.sizes:
            from verify_ce_vid1_matrix import fixture
            for w,h in ((352,288),(720,480)):
                stream = root/f'{w}x{h}.264'
                stream.write_bytes(b''.join(fixture(w,h,'baseline',30,1500)[0]))
                exercise(args,stream,w,h,4)
        if args.vectors:
            for w, h in ((320,240), (640,360), (800,480)):
                folder = args.vectors / f'{w}x{h}'
                info = json.loads((folder/'vector.json').read_bytes())
                stream = folder/'input.h264'
                assert hashlib.sha256(stream.read_bytes()).hexdigest() == info['stream_sha256']
                exercise(args, stream, w, h, 4, info['frames_i420_sha256'])
        if args.bundle:
            assert hashlib.sha256(args.bundle.read_bytes()).hexdigest() == (
                '459d88c7188fac4228215c2137a27e5f90cd2b05f7534d72482a0c5f563d9c18')
            with zipfile.ZipFile(args.bundle) as z:
                for name in ('bp30_800x480_25', 'bp31_800x480_30'):
                    stream = root/(name+'.264')
                    stream.write_bytes(z.read(stream.name))
                    exercise(args, stream, 800, 480, 1,
                             [hashlib.sha256(z.read(name+'.i420')).hexdigest()])
        for level, hz in ((30,27), (31,30)):
            stream = root/f'level{level}.264'
            count = args.count if level == 31 else 4
            stream.write_bytes(b''.join(packets(level,hz,count)))
            exercise(args, stream, 800, 480, count)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bridge', type=Path, required=True)
    parser.add_argument('--lib', type=Path, required=True)
    parser.add_argument('--vectors', type=Path)
    parser.add_argument('--bundle', type=Path)
    parser.add_argument('--dmb', type=Path)
    parser.add_argument('--dmb-count', type=int, default=4)
    parser.add_argument('--sizes', action='store_true')
    parser.add_argument('--count', type=int, default=4)
    main(parser.parse_args())
