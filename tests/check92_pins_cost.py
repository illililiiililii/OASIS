"""Compare full OMAP level traversals, including the timer and independent USB DMA."""
from contextlib import nullcontext
from hashlib import sha256
import json
from statistics import median
from time import perf_counter_ns,thread_time_ns
import sys

from check92_pins import native,EXT
from check92_pins_unit import board,wire,fill
from oasis92_sources import packed_sources
from oasis92_preference import LocalThread


def report(*args):
    if not __debug__ or LocalThread().masks()!=(0xf00,4095):
        raise ValueError('reviewed PC test mask required')
    if any(not n.isascii() or not n.isdecimal() for n in args):
        raise ValueError('optional IRQ numbers only')
    selected=list(map(int,args))
    methods={'original':nullcontext,'packed':packed_sources,'native':native}
    rows={k:[] for k in methods}
    answers=[]
    total=0
    for name in ('original','packed','native','native','original','packed',
                 'packed','native','original','native','packed','original'):
        cpu=wall=0
        series=[]
        with board() as ctl:
            wire(ctl)
            routes=selected or list(ctl.sources)
            if not set(routes)<=ctl.sources.keys():
                raise ValueError('bank missing')
            for i in range(3):
                ctl.write(0x84+32*i,4,0xffffffff)
            for irq in routes:
                ctl.write(0x88+32*(irq//32),4,1<<(irq%32))
            with methods[name](ctl):
                for i in range(64):
                    fill(ctl,i)
                    expected=ctl.pending()
                    traversal=ctl.pending
                    begin=perf_counter_ns()
                    ticks=thread_time_ns()
                    for _ in range(512):
                        if traversal()!=expected:
                            raise ValueError('IRQ state changed')
                    cpu+=thread_time_ns()-ticks
                    wall+=perf_counter_ns()-begin
                    series.append((expected,ctl.sources[37].previous,ctl.sources[37].data[0x18]))
            total+=64*512
            answers.append(series)
            assert series==answers[0]
        rows[name].append([round(n/(64*512*1000),4) for n in (cpu,wall)])
    return dict(keys=['cpu_us','wall_us'],routes=routes,polls=total,extension=EXT,
                digest=sha256(repr(answers[0]).encode('ascii')).hexdigest(),
                medians={name:[median(x) for x in zip(*v)] for name,v in rows.items()},pairs=rows)


if __name__=='__main__':
    print(json.dumps(report(*sys.argv[1:]),indent=2,allow_nan=False))
