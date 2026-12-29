"""Alternating microbenchmark. No boot or frame-rate claim is made from this test."""
from contextlib import ExitStack
import json
from statistics import median
from time import process_time_ns, perf_counter_ns
from test_dispatch91 import Sample


def measure(fast, masked, n=30000):
    r=Sample(fast)
    from unicorn.arm_const import UC_ARM_REG_CPSR
    r.cpu.reg_write(UC_ARM_REG_CPSR,0x93 if masked else 0x13)
    r.timer.write(0x38,4,0xffffffff)
    with ExitStack() as stack:
        r.install(stack)
        wall,cpu=perf_counter_ns(),process_time_ns()
        for i in range(n):
            r.step(i*1027)
        delta=process_time_ns()-cpu,perf_counter_ns()-wall
        return r.state(), [round(t/1e6,3) for t in delta]


def compare(masked):
    data=[[],[]]
    ref=None
    for fast in (0,1,1,0,0,1,1,0):
        state,times=measure(fast,masked)
        if ref is None:
            ref=state
        assert ref==state
        data[fast].append(times)
    return dict(ms_cpu_wall=data,median_ms=[list(map(median,zip(*xs))) for xs in data])


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    print(json.dumps(dict(enabled=compare(False),masked=compare(True)),indent=2))
