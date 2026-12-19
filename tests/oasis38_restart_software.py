"""Exercise the compiled CE software decoder at a clean restart boundary.
No hardware path, phone content or guess at a peer's missing parameter sets.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import re

import emulate_ce_usb
from verify_ce_vid1_video import Vid1
from verify_ce_vid1_matrix import fixture


class Frames(Vid1):
    def planar(self, ctx, geometry, data, *_):
        result = super().planar(ctx, geometry, data)
        self.frames.append(sha256(self.cpu.mem_read(data, 576000)).hexdigest())
        return result


def check(build, inputs, expected):
    m = Frames(build, 'software-selected', 800, 480)
    m.frames = []
    d = m.open_decoder()
    assert d
    try:
        codes = [m.send(d, packet) for packet in inputs]
        assert codes == expected, codes
    finally:
        m.call('i30_video_close', d)
    assert not m.open_attempts and not m.hardware_frames
    return m.frames


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('--rom-exports', required=True, type=Path)
    args = parser.parse_args()
    if not __debug__:
        raise ValueError('require assertions')
    emulate_ce_usb.FORMAT = args.rom_exports.resolve(strict=True)
    packets, _ = fixture(800,480,'baseline',30,1500)
    au = packets[0]
    units = [(m.start(), au[m.end()] & 31) for m in re.finditer(rb'\x00\x00\x00?\x01', au)]
    assert [n for _,n in units] == [7,8,6,5]
    params, idr = au[:units[2][0]], au[units[-1][0]:]
    control = check(args.build, packets[:2], [1,1])
    assert len(control) == 2 and control[0] != control[1]
    assert check(args.build, [params,idr,packets[1]], [0,1,1]) == control
    assert not check(args.build, [idr], [0xffffffff])
    assert not check(args.build, [params,packets[1]], [0,0xffffffff])
    print('Contiguous and split headers agree:', *control)
