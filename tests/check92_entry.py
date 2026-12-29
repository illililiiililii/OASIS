"""Alternate original and ordered exception entry on the same Win64 CPU model."""
from contextlib import ExitStack
import json
from statistics import median
from time import process_time_ns,perf_counter_ns

from entry92_pc import vector_entry, ROUTES, WORDS
from gd13my_arm import RM
from oasis89_cp import address_registers, scalar_registers, scalar_writes
from test_entry92 import invoke, machine


def measure(enabled, runs):
    cpu = machine()
    with ExitStack() as stack:
        if enabled:
            stack.enter_context(vector_entry(cpu))
        for helper in address_registers, scalar_registers, scalar_writes:
            stack.enter_context(helper(cpu))
        results = []
        for i in range(4):
            status = 0x60000013
            pc = 0x4000 + 4*i
            results.append(invoke(cpu,ROUTES[i],status,pc))
        start = perf_counter_ns()
        cpu_ns = process_time_ns()
        for i in range(runs):
            invoke(cpu,ROUTES[i&3],0x60000013,0x4000+4*(i&4095))
        cpu_ns = process_time_ns()-cpu_ns
        dt = perf_counter_ns()-start
        snapshot = results + list(map(cpu.reg_read,RM+WORDS))
    return dict(us=round(dt/runs/1000,4),cpu_ms=round(cpu_ns/1e6,3)), snapshot


def compare():
    if not __debug__:
        raise ValueError('checks required')
    reference = None
    raw = [[],[]]
    n=16384
    for enabled in (False,True,True,False)*2:
        result, snapshot = measure(enabled,n)
        if reference is None:
            reference = snapshot
        assert snapshot==reference
        raw[int(enabled)].append(result)
    return dict(entries=n,order='ABBAABBA',reference=raw[0],entry=raw[1],
                median_us=[median(row['us'] for row in case) for case in raw])


if __name__=='__main__':
    print(json.dumps(compare(),indent=2))
