"""CPU cost of the identical no-interrupt polling path. Never a CE speed claim."""
from time import thread_time_ns
from statistics import median
import json
import sys
from oasis89_poll import reader
from test_oasis89_poll import setup
from emulate_gd13my import KernelRun
from unicorn.arm_const import UC_ARM_REG_CPSR
from pathlib import Path


def measure():
    n=50000
    out={}
    for masked in (0,128):
        g=setup()
        ref=KernelRun.poll_irq.__get__(g)
        fast=reader(g)
        g.cpu.reg_write(UC_ARM_REG_CPSR,19|masked)
        cost={'baseline':[],'cell':[]}
        for k in range(10):
            for f in ([ref,fast] if k%2==0 else [fast,ref]):
                g.clock_units=g.irq_poll_at=g.irq_controller.calls=0
                start=thread_time_ns()
                for i in range(n):
                    f(g.cpu,0x10000)
                    g.clock_units+=1024
                t=thread_time_ns()-start
                assert g.irq_poll_at==n*1024 and g.irq_controller.calls==(0 if masked else n)
                assert not g.irq_counts and g.irq_controller.active is None
                if k>=2:cost['baseline' if f is ref else 'cell'].append(round(t/n,2))
        out[str(masked)]=dict(ns_per_poll=cost,median={k:median(v) for k,v in cost.items()},
                              polls_per_trial=n,skipped_warmup=2)
    return out


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=1:raise ValueError('local only')
    print(json.dumps(measure(),indent=2))
