"""Observe ARM translation time separately from per-poll and UI time. Offline only."""
import ctypes as c
from hashlib import sha256
import json
import os
from pathlib import Path
from struct import pack
import sys
from time import perf_counter_ns,thread_time_ns
from unittest.mock import patch

from engine95_cost import FIELDS,AREA
from check92_engine import check,sample

ENGINE='cost2'
TRACE='d4ab44597c94495a2d5281d674ede98ee276377c5a99315476dfa2c593e71cbf'


def isolated():
    path=check(ENGINE)
    if (not __debug__ or 'unicorn' in sys.modules or 'LIBUNICORN_PATH' in os.environ
            or Path.cwd()!=AREA.parents[2]/'Repo'):
        raise ValueError('fresh local ARM worker only')
    os.environ['LIBUNICORN_PATH']=str(path.parent)
    from unicorn.unicorn_py3.unicorn import uclib
    from oasis92_preference import LocalThread
    assert path.samefile(uclib._name) and LocalThread().masks()==(0xf00,4095)
    uclib.begin_cost95.argtypes=(c.c_void_p,)
    uclib.read_cost95.argtypes=(c.c_void_p,c.POINTER(c.c_uint64),c.c_uint32,c.c_uint32)
    return uclib


class Counts:
    def __init__(self,lib,uc):
        self.lib=lib
        self.uc=uc
        self.handle=c.cast(uc._uch,c.c_void_p)
        assert self.handle and lib.begin_cost95(self.handle)==1
        self.start=perf_counter_ns()
        self.thread=thread_time_ns()

    def read(self,end=False):
        values=(c.c_uint64*len(FIELDS))()
        assert self.lib.read_cost95(self.handle,values,len(FIELDS),int(end))==1
        raw=dict(zip(FIELDS,values,strict=True))
        assert raw['frequency']>0 and raw['lookup']>=raw['miss'] and raw['attempted']>=raw['completed']
        assert raw['total']>=raw['intermediate']+raw['backend']
        return dict(raw,wall=perf_counter_ns()-self.start,thread=thread_time_ns()-self.thread)


def smoke(lib):
    for n in (1,2,6,30,512,513,1024):
        stop_boundary(lib,n)
    verified=sample(ENGINE)
    assert verified['trace']==TRACE
    print('reference trace',verified['trace'],flush=True)


def stop_boundary(lib,n):
    from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
    from unicorn.arm_const import UC_ARM_REG_R0
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    base=0x10000
    cpu.mem_map(base,16384)
    cpu.mem_write(base,pack('<II',0xe2800001,0xeaffffff)*n)
    scope=Counts(lib,cpu)
    scratch=(c.c_uint64*len(FIELDS))()
    assert not lib.begin_cost95(scope.handle) and not lib.read_cost95(None,scratch,len(FIELDS),0)
    assert not lib.read_cost95(scope.handle,scratch,len(FIELDS)-1,0)
    cpu.emu_start(base,base+8*n)
    cold=scope.read()
    for _ in range(12):
        cpu.emu_start(base,base+8*n)
    warm=scope.read()
    cpu.ctl_flush_tb()
    cpu.emu_start(base,base+8*n)
    last=scope.read(True)
    assert not lib.read_cost95(scope.handle,scratch,len(FIELDS),0)
    assert cpu.reg_read(UC_ARM_REG_R0)==14*n
    # Unicorn retires two TBs around this synthetic 'until' address
    # at the end of each call, even if no guest memory has changed.
    for record,calls,expected in ((cold,1,n+1),(warm,13,n+25),(last,14,2*n+26)):
        assert record['invalidated']==2*calls
        assert record['completed']==record['attempted']==record['miss']==expected
        assert record['flush']==(calls==14)
    assert 0<cold['total']<warm['total']<last['total']
    print(n,'cold + warm + flush',cold['completed'],warm['completed'],last['completed'],flush=True)


def panel(lib,number):
    if not number.isdecimal() or int(number)<17:
        raise ValueError('fresh comparison required')
    from check92_current import run,Current,ROOT,audit
    from view_gd13my import WindowedRun
    from check92_panel import STEPS
    run_window,begin=WindowedRun.run_window,Current.start
    entries=[]
    counts=None
    def test(guest,*args,**kwargs):
        nonlocal counts
        assert counts is None and guest.phone_port.phone is None and not guest.phone_port.controller.connected
        counts=Counts(lib,guest.cpu)
        try:
            return run_window(guest,*args,**kwargs)
        finally:
            entries.append(('end',counts.read(True)))
    def stage(owner,guest,*args):
        assert counts.uc is guest.cpu
        entries.append((STEPS[len(owner.runs)],counts.read()))
        return begin(owner,guest,*args)
    with patch.object(WindowedRun,'run_window',test),patch.object(Current,'start',stage):
        run(number,'bt-guide')
    assert [k for k,r in entries]==[*STEPS,'end']
    info=audit(number)
    with (ROOT/('panel'+number)/'cost95.json').open('x') as out:
        json.dump(dict(engine=ENGINE,dll=sha256(check(ENGINE).read_bytes()).hexdigest(),entries=entries,
                       source=info['source']),out,indent=2,allow_nan=False)


if __name__=='__main__':
    arg,=sys.argv[1:]
    library=isolated()
    if arg=='smoke':
        smoke(library)
    else:
        panel(library,arg)
