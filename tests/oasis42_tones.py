"""Synthetic Dual phone only. Supply blocks=2. No input from the Samsung relay."""
import math
import cmath
import struct
from pathlib import Path
import sys
from oasis32_guest import Dual, v


class Pilot(Dual):
    def send(self, code, data=b'', **options):
        if code == 0 and options.get('channel') == 6 and not self.guide_acks:
            if self.blocks != 2 or len(data) != 648:
                raise ValueError('expected 40 ms guide fixture')
            lead = v.pcm_bytes(round(2200 * math.sin(math.tau*1800*i/16000)) for i in range(320))
            return v.GearheadStartupPhone.send(self, code, data[:8]+lead+data[8:], **options)
        return super().send(code, data, **options)


def onset(data):
    # SAF writes, mixer fills and virtual McBSP in this fixture are 44.1 kHz S16 stereo.
    samples = struct.unpack('<%dh' % (len(data)//2), data)[::2]
    start = next(i for i, x in enumerate(samples) if abs(x) > 5)
    segment = samples[start:start+4160]
    result = {}
    for hz in (400,1200,1800):
        k = [cmath.exp(2j * cmath.pi*hz*j/44100)*2/441 for j in range(441)]
        result[hz] = round(max(abs(sum(x*y for x,y in zip(segment[i:i+441], k)))
                               for i in range(0, len(segment)-441, 110)))
    return result


if __name__ == '__main__':
    for file in sys.argv[1:]:
        print(Path(file).name, onset(Path(file).read_bytes()))
