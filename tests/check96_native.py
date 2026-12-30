"""Sample only the calling ARM thread inside a fresh, isolated PC50 test."""
from bisect import bisect_right
from collections import Counter
import ctypes as c
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from time import thread_time_ns,perf_counter_ns,sleep
from unittest.mock import patch

from check96_store import load,panel,timing
from check92_engine import ROOT,check


SELF='2bb07eef4eead36246a0ba6f0705916267cc76d0c4f658cf98a7d2fe9ad617f8'
MAP='40fb3f80a50d32c2c9785e8d985aa3ab77e453699ffe4ce2f09737e077ed3d55'


class Row(c.Structure):
    _fields_=[(k,c.c_uint64) for k in ('pc','cycles','tick','overhead')]+[
        ('kind',c.c_uint32),('protect',c.c_uint32),('region',c.c_uint64)]


def symbols():
    path=check('store1').with_suffix('.map')
    assert path.resolve()==path and sha256(path.read_bytes()).hexdigest()==MAP
    table={}
    for line in path.read_bytes().splitlines():
        m=re.match(rb'\s+0001:[0-9A-Fa-f]+\s+(\S+)\s+([0-9a-fA-F]+)\s+f\s+',line)
        if m:
            rva=int(m[2],16)-0x180000000
            table.setdefault(rva,set()).add(m[1].decode('ascii'))
    assert len(table)>500
    return sorted(table),{key:'|'.join(sorted(values)) for key,values in table.items()}


def prepare():
    lib=load()
    file=ROOT/'self1/self96.dll'
    if (not __debug__ or file.resolve()!=file or sha256(file.read_bytes()).hexdigest()!=SELF or
            c.sizeof(Row)!=48):
        raise ValueError('internal sampling build required')
    profiler=c.WinDLL(str(file))
    profiler.start96.argtypes=()
    profiler.finish96.argtypes=(c.POINTER(c.POINTER(Row)),)
    k=c.WinDLL('kernel32')
    assert not k.IsDebuggerPresent()
    freq=c.c_int64()
    assert k.QueryPerformanceFrequency(c.byref(freq)) and freq.value>0
    k.GetModuleHandleExW.argtypes=(c.c_ulong,c.c_void_p,c.POINTER(c.c_void_p))
    k.GetModuleFileNameW.argtypes=(c.c_void_p,c.c_wchar_p,c.c_ulong)
    entries,names=symbols()
    pages={}
    def symbol(row):
        rel=row.pc-lib._handle
        if 0x1000<=rel<0xa5aa8:
            i=bisect_right(entries,rel)-1
            return 'uc/'+(names[entries[i]] if i>=0 else 'unknown')
        if row.kind==0x20000 and row.protect&0xf0:
            return 'private-exec/'+('large' if row.region>=2**20 else 'small')
        page=row.pc>>12
        if page not in pages:
            mod=c.c_void_p()
            name=c.create_unicode_buffer(1024)
            group='other'
            if k.GetModuleHandleExW(6,row.pc,c.byref(mod)) and k.GetModuleFileNameW(mod,name,len(name)):
                dll=Path(name.value).name.lower()
                group=dll if dll.startswith(('python','ntdll','kernel','ucrt','vcruntime','libffi',
                    '_ctypes','gd13my','opengl','gdi','msvcp','user32','win32u','d3d','avcodec')) else 'other'
            pages[page]=group
        return pages[page]
    def run(call):
        assert profiler.start96()==1
        out=c.POINTER(Row)()
        begin,cpu=perf_counter_ns(),thread_time_ns()
        try:
            call()
        finally:
            elapsed,spent=perf_counter_ns()-begin,thread_time_ns()-cpu
            n=profiler.finish96(c.byref(out))
            assert 20<n<160000
        all_pc,active=Counter(),Counter()
        low=Counter()
        bins=Counter()
        overhead=0
        prev=None
        for row in out[:n]:
            name=symbol(row)
            all_pc[name]+=1
            overhead+=row.overhead
            if prev is not None:
                assert prev.cycles<=row.cycles and prev.tick<row.tick
                # Suspension itself can wake a sleeping thread. Flag short
                # cycle deltas separately. They are not converted to seconds.
                work=row.cycles-prev.cycles
                bins[str(work.bit_length())]+=1
                if work>=262144:
                    active[name]+=1
                else:
                    low[name]+=1
            prev=row
        return dict(engine='store1',mode=0,sampler=SELF,map_hash=MAP,wall_s=elapsed/1e9,
                    arm_thread_cpu_s=spent/1e9,estimated_capture_s=round(overhead/freq.value,6),
                    sample_count=n,active_count=sum(active.values()),
                    active=dict(active.most_common()),all_pc=dict(all_pc.most_common()),
                    low=dict(low.most_common()),cycle_bits=dict(bins))
    return lib,run


def main(arg):
    lib,profile=prepare()
    if arg=='smoke':
        def exercise():
            sleep(.16)
            for _ in range(10):
                timing(lib,0)
        data=profile(exercise)
        assert any(k.startswith('uc/') for k in data['active'])
        assert data['sample_count']-data['active_count']>=10
    else:
        if not arg.isdecimal() or int(arg)<26:
            raise ValueError('new PC50 run required')
        from view_gd13my import WindowedRun
        base=WindowedRun.run_window
        trace=[]
        def measured(guest,*args,**kwargs):
            assert not trace and guest.phone_port.phone is None and not guest.phone_port.controller.connected
            result=[]
            trace.append(profile(lambda:result.append(base(guest,*args,**kwargs))))
            return result[0]
        with patch.object(WindowedRun,'run_window',measured):
            panel(lib,arg,0,store_mode=0)
        data,=trace
        with (ROOT.parent/('panel'+arg)/'native96.json').open('x') as f:
            json.dump(data,f,allow_nan=False)
    print(json.dumps({k:v for k,v in data.items() if k not in ('active','all_pc')}))
    print(list(data['active'].items())[:15])


if __name__=='__main__':
    main(*sys.argv[1:])
