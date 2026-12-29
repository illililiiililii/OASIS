"""PC desktop, pair two complete native outputs on identical inputs."""
from hashlib import sha256
from random import Random
from statistics import median
from time import perf_counter_ns
import json
from check89_rgb import Native89, LcdDisplay, capture, plane, video, test


def compare():
    if not __debug__:
        raise ValueError('assertions required')
    pair = (Native89(), Native89(compact90=True))
    result = {'differential':test(pair[1]), 'dimensions':[800,480]}
    d = LcdDisplay()
    rng = Random(90)
    d.active = plane(1,800,480)
    for name, rgb in [('solid',bytes(768000)),('last',bytes(767999)+b'\x80'),
                      ('map',rng.randbytes(768000)),('overlay',b'\x18\xf8'*384000)]:
        mem = {1:rgb}
        if name == 'overlay':
            d.uyvy = (video(2,0,0,800,480,800,480),)
            d.color_key = 0xf818
            mem[2] = rng.randbytes(768000)
        d._native89 = None
        golden = capture(d,mem)
        assert golden[0]['uniform'] == (name == 'solid')
        times = [[],[]]
        for i in range(20):
            for k in ((1,0) if i%2 else (0,1)):
                d._native89 = pair[k]
                start = perf_counter_ns()
                actual = capture(d,mem)
                elapsed = perf_counter_ns()-start
                assert golden == actual
                if i>=2:
                    times[k].append(elapsed)
        result[name] = dict(frames=len(times[0]), sha256=sha256(golden[1]).hexdigest(),
                            median_ms=[round(median(row)/1e6,4) for row in times])
    return result


if __name__ == '__main__':
    print(json.dumps(compare(),indent=2))
