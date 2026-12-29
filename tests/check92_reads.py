"""Time scalar reads separately from complete ARM/IRQ progress."""
from hashlib import sha256
import json
import sys
from statistics import median
from time import perf_counter_ns,thread_time_ns

from check92_preference import evaluate
from oasis89_cp import scalar_registers
from oasis92_preference import LocalThread
from test_oasis89_cp import machine,PSR


def lookup(enabled):
    cpu=machine()
    if enabled=='native':
        from check92_regs import registers
        context=registers(cpu)
    else:
        context=scalar_registers(cpu,short_reads=enabled)
    with context:
        cpu.reg_write(PSR,0x20000113)
        read=cpu.reg_read
        n=200000
        start,cost=perf_counter_ns(),thread_time_ns()
        total=sum(read(PSR) for _ in range(n))
        t=thread_time_ns()-cost
        dt=perf_counter_ns()-start
        assert total==n*0x20000113
    return round(t/1e6,4),round(dt/1e6,4)


def report(*args):
    if args not in ((),('native',)):
        raise ValueError('use no argument or native')
    candidate='native' if args else True
    if not __debug__:
        raise ValueError('checks required')
    thread=LocalThread()
    assert thread.masks()==(0xf00,4095)
    reference=None
    rows=[]
    for enabled in (False,candidate,candidate,False,candidate,False,False,candidate):
        cpu,wall=lookup(enabled)
        state,result=evaluate('packed',thread,2_000_000,short_reads=enabled)
        if reference is None:
            reference=state
        assert state[11]==123 and reference==state
        rows.append(dict(short_reads=enabled,read_cpu=cpu,read_wall=wall,
                         arm_cpu=result['cpu_ms'],arm_wall=result['ms']))
    summary={label:{key:round(median(x[key] for x in rows if x['short_reads']==mode),4)
                     for key in ('read_cpu','read_wall','arm_cpu','arm_wall')}
             for label,mode in (('normal',False),('native' if args else 'short',candidate))}
    return dict(read_count=200000,instructions=16000000,device_polls=state[11],
                digest=sha256(repr(reference).encode('ascii')).hexdigest(),medians_ms=summary,rows_ms=rows)


if __name__=='__main__':
    print(json.dumps(report(*sys.argv[1:]),indent=2,allow_nan=False))
