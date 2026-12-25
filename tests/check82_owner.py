"""Measure only the first rear transition on the pinned .061 CE candidate."""
from pathlib import Path
from check81_composition import validate_app
from oasis79_order import read


def measure(folder, nested=False):
    result=validate_app(folder)
    events,_,frames=read(folder)
    def one(pc):
        hit,=[e for e in events if e.get('pc')==hex(pc)]
        return hit
    def tick(pc):
        return one(pc)['tick']-frames[1]['ticks']
    report=dict(dispatch=tick(0x5350c), enter=tick(0x5351c),
                leave=tick(0x53520), foreground=tick(0x5314c),
                copy=result['copy_ticks'])
    times=list(report.values())[:4]
    if nested:
        a,b=one(0x26c24),one(0x26c28)
        if a['args'][1:]!=[0xffffffff,800,0] or not b['args'][0]:
            raise ValueError('different SetWindowPos request or failure')
        times[2:2]=[tick(0x26c24),tick(0x26c28)]
        report.update(window_ticks=b['tick']-a['tick'], frames=[a['frame'],b['frame']])
    if times!=sorted(times) or times[0]<0:
        raise ValueError('rear event order')
    return report


if __name__=='__main__':
    import sys
    outer,child=map(Path,sys.argv[1:])
    print(measure(outer))
    print(measure(child,True))
