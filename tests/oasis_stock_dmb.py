"""Drive the stock ARM DMB Lock/IOCTL/Unlock block against the offline C64x+."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import av
import pefile
from gd13my_vid1 import Vid1Layout
from verify_ce_dsp_frame_lease import frame_case, DMB_SHA256
from oasis_stock_core import run


class Transport:
    layout = Vid1Layout(352, 240, 704)

    def __init__(self, dmb, packets):
        raw = dmb.read_bytes()
        if sha256(raw).hexdigest() != DMB_SHA256:
            raise ValueError('wrong TDMB image')
        self.pe = pefile.PE(data=raw)
        self.packets = packets

    def __call__(self, inputs, submit):
        self.inputs, self.submit = inputs, submit
        displayed = frame_case(self.pe, 0, video=self, packets=self.packets, stock_fields=True)
        assert next(inputs, None) is None
        return displayed

    def decode(self, encoded, write):
        size = next(self.inputs)
        assert size == len(encoded) and self.expected == encoded
        self.fields = self.submit(size)
        assert self.fields['status'] == 0 and self.fields['consumed'] == size
        write(0, self.surface)
        return size


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for arg in ('--dmb', '--ts', '--lib', '--bridge'):
        parser.add_argument(arg, type=Path, required=True)
    parser.add_argument('--frames', type=int, default=300)
    parser.set_defaults(width=352,height=240,model=True,explore=True,low=True,query=True,
                        request=None,follow=True,pa=0x60100000,dump=None,cycles=2500000000)
    args = parser.parse_args()
    if not __debug__ or not 2 <= args.frames <= 300:
        raise ValueError('requires assertions and 2..300 frames')
    with av.open(str(args.ts)) as container:
        packets = [bytes(p) for p in container.demux(video=0) if p.size][:args.frames]
    with TemporaryDirectory() as tmp:
        args.stream = Path(tmp)/'dmb.264'
        args.stream.write_bytes(b''.join(packets))
        args.dmb_driver = Transport(args.dmb, packets)
        result = run(args)
    assert not result['faults'] and len(result['frames']) == args.frames
    assert result['vid']['markers'] == [None, *range(1,args.frames)]
    for i, row in enumerate(result['frames']):
        assert all(row['internal_'+c+'_errors'] == 0 for c in 'yuv')
        assert not i or not (row['y_errors'] or row['uv_errors'])
    print(args.frames, 'Unlock calls, first black, all following frame IDs and UYVY exact')
