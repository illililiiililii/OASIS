"""Offline comparison of software address translation. No phone or live worker."""
import ctypes as c
import json
import os
from pathlib import Path
from struct import pack
import sys
from time import perf_counter_ns,thread_time_ns
from unittest.mock import patch

from check92_engine import check,sample,PINS
from check95_cost import TRACE
from engine95_tlb import AREA,FIELDS

ENGINE='tlb1'


def isolated(engine=ENGINE):
    if engine not in (ENGINE,'region1','store1','pages1'):
        raise ValueError('unknown memory trial')
    unit=check(engine)
    if (not __debug__ or 'unicorn' in sys.modules or 'LIBUNICORN_PATH' in os.environ
            or Path.cwd()!=AREA.parents[2]/'Repo'):
        raise ValueError('fresh isolated ARM process required')
    os.environ['LIBUNICORN_PATH']=str(unit.parent)
    from unicorn.unicorn_py3.unicorn import uclib
    from oasis92_preference import LocalThread
    assert unit.samefile(uclib._name) and LocalThread().masks()==(0xf00,4095)
    uclib.begin_tlb95.argtypes=(c.c_void_p,c.c_uint32)
    uclib.read_tlb95.argtypes=(c.c_void_p,c.POINTER(c.c_uint64),c.c_uint32,c.c_uint32)
    return uclib


class Counts:
    def __init__(self,lib,cpu,minimum):
        self.lib=lib
        self.cpu=cpu
        self.handle=c.cast(cpu._uch,c.c_void_p)
        assert self.handle and lib.begin_tlb95(self.handle,minimum)==1
        self.start=perf_counter_ns()
        self.thread=thread_time_ns()

    def read(self,end=False):
        values=(c.c_uint64*len(FIELDS))()
        assert self.lib.read_tlb95(self.handle,values,len(FIELDS),int(end))==1
        raw=dict(zip(FIELDS,values,strict=True))
        assert raw['victim_search']>=raw['victim_found']
        assert raw['flush_contexts']>=max(raw['floor_requests'],raw['resize_requests'])
        return dict(raw,wall=perf_counter_ns()-self.start,thread=thread_time_ns()-self.thread)


def conflict(lib,minimum):
    from unicorn import (Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_CTL_TLB_FLUSH,UC_CTL_IO_WRITE,UcError,
                         UC_PROT_READ,UC_PROT_WRITE,UC_ERR_WRITE_PROT)
    from unicorn.arm_const import UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R5
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    base=0x10000
    data=0x200000
    page=cpu.ctl_get_page_size()
    stride=page*256
    addresses=[data+i*stride for i in range(4)]
    cpu.mem_map(base,page)
    for address in addresses:
        cpu.mem_map(address,page,UC_PROT_READ|UC_PROT_WRITE)
    # Add one to each of four page-aligned words for each pass.
    code=pack('<10I',0xe1a01002,0xe3a00004,0xe5914000,0xe2844001,0xe5814000,
              0xe0811003,0xe2500001,0x1afffff9,0xe2555001,0x1afffff5)
    cpu.mem_write(base,code)
    assert not lib.begin_tlb95(cpu._uch,513)
    observer=Counts(lib,cpu,minimum)
    try:
        assert not lib.begin_tlb95(cpu._uch,0)
        def cycle(n):
            cpu.reg_write(UC_ARM_REG_R2,data)
            cpu.reg_write(UC_ARM_REG_R3,stride)
            cpu.reg_write(UC_ARM_REG_R5,n)
            cpu.emu_start(base,base+len(code),count=30*n)
            assert cpu.reg_read(UC_ARM_REG_R5)==0
        cycle(1)
        cpu.ctl(UC_CTL_TLB_FLUSH,UC_CTL_IO_WRITE)
        cycle(8192)
        result=observer.read()
        assert all(cpu.mem_read(a,4)==pack('<I',8193) for a in addresses)
        assert result['flush_contexts'] and result['entries_cleared']>=minimum*result['flush_contexts']
        assert bool(result['floor_requests'])==bool(minimum)
        # A mapping change must still enforce read-only access. Replacing the
        # page at the same address must expose only the new zero-filled page.
        cpu.mem_protect(data,page,UC_PROT_READ)
        cpu.reg_write(UC_ARM_REG_R1,data)
        try:
            cpu.emu_start(base+16,base+20)
        except UcError as ex:
            assert ex.errno==UC_ERR_WRITE_PROT
        else:
            raise AssertionError('read-only mapping accepted a store')
        assert cpu.mem_read(data,4)==pack('<I',8193)
        cpu.mem_unmap(data,page)
        cpu.mem_map(data,page,UC_PROT_READ|UC_PROT_WRITE)
        cycle(1)
        assert [cpu.mem_read(a,4) for a in addresses]==[pack('<I',v) for v in (1,8194,8194,8194)]
        return result
    finally:
        observer.read(end=True)


def smoke(lib):
    records={}
    for minimum in (0,512,1024,2048):
        row=records[minimum]=conflict(lib,minimum)
        print(minimum,json.dumps(row),flush=True)
    assert records[0]['victim_search']>records[1024]['victim_search']
    assert sample(ENGINE)['trace']==TRACE
    print('reference trace',TRACE,flush=True)


def panel(lib,number,minimum,*,region_mode=None,store_mode=None,page_mode=None):
    engine=ENGINE
    observe=Counts
    if region_mode is not None:
        from check95_region import RegionCounts
        if minimum or region_mode not in (0,1,2):
            raise ValueError('isolated region test required')
        engine='region1'
        observe=RegionCounts
    if store_mode is not None:
        from check96_store import StoreCounts
        if minimum or region_mode is not None or store_mode not in (0,1):
            raise ValueError('isolated store test required')
        engine='store1'
        observe=StoreCounts
    if page_mode is not None:
        from check96_pages import PageCounts
        if minimum or region_mode is not None or store_mode is not None or page_mode not in (0,1,2):
            raise ValueError('isolated page test required')
        engine='pages1'
        observe=PageCounts
    assert check(engine).samefile(lib._name)
    if (not number.isdecimal() or int(number)<19 or minimum not in (0,512,1024,2048)):
        raise ValueError('fresh offline guest required')
    from check92_current import run,Current,ROOT,audit
    from view_gd13my import WindowedRun
    from check92_panel import STEPS
    run_window,begin=WindowedRun.run_window,Current.start
    entries=[]
    counts=None
    def test(guest,*args,**kwargs):
        nonlocal counts
        assert counts is None and guest.phone_port.phone is None and not guest.phone_port.controller.connected
        option=minimum if region_mode is None else region_mode
        if page_mode is not None:
            option=page_mode
        counts=observe(lib,guest.cpu,option if store_mode is None else store_mode)
        try:
            return run_window(guest,*args,**kwargs)
        finally:
            entries.append(('end',counts.read(True)))
    def stage(owner,guest,*args):
        assert counts.cpu is guest.cpu
        entries.append((STEPS[len(owner.runs)],counts.read()))
        return begin(owner,guest,*args)
    with patch.object(WindowedRun,'run_window',test),patch.object(Current,'start',stage):
        run(number,'bt-guide')
    assert [k for k,r in entries]==[*STEPS,'end']
    meta=audit(number)
    with (ROOT/('panel'+number)/'tlb95.json').open('x') as out:
        record=dict(engine=engine,dll=PINS[engine],minimum=minimum,entries=entries,source=meta['source'])
        if region_mode is not None:
            record['region_mode']=region_mode
        if store_mode is not None:
            record['store_mode']=store_mode
        if page_mode is not None:
            record['page_mode']=page_mode
        json.dump(record,out,indent=2,allow_nan=False)


if __name__=='__main__':
    library=isolated()
    if sys.argv[1:]==['smoke']:
        smoke(library)
    else:
        index,limit=sys.argv[1:]
        panel(library,index,int(limit))
