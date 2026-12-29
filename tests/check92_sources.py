"""Time a mixed OMAP IRQ traversal. Do not infer guest speed from a polling loop."""
from contextlib import nullcontext
import json
from random import Random
from statistics import median
from time import perf_counter_ns,thread_time_ns

from oasis92_sources import packed_sources
from test_sources92 import board,randomize


def compare():
    timing=[[],[]]
    reference=None
    times=512
    rounds=64
    for fast in (0,1,1,0,0,1,1,0):
        rand=Random(92)
        cpu=wall=0
        series=[]
        with board() as ctrl, packed_sources(ctrl) if fast else nullcontext():
            for _ in range(rounds):
                randomize(ctrl,rand)
                expected=ctrl.pending()
                w=perf_counter_ns()
                c=thread_time_ns()
                for _ in range(times):
                    pending=ctrl.pending()
                    if pending!=expected:
                        raise ValueError('unstable poll')
                cpu+=thread_time_ns()-c
                wall+=perf_counter_ns()-w
                series.append(expected)
        if reference is None:
            reference=series
        assert series==reference
        timing[fast].append([round(t/(rounds*times*1000),4) for t in (cpu,wall)])
    return dict(polls=times*rounds,board_states=rounds,thread_and_wall_us=timing,
                medians_us=[list(map(median,zip(*xs))) for xs in timing])


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    print(json.dumps(compare(),allow_nan=False,indent=2))
