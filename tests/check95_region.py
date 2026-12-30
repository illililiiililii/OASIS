"""Compare address-space lookups on a single offline ARM worker."""
import ctypes as c
import json
from statistics import median
from struct import pack
import sys
from time import perf_counter_ns

from check92_engine import sample
from check95_tlb import Counts,TRACE,isolated,panel
from engine95_region import FIELDS

ENGINE='region1'


class RegionCounts(Counts):
    def __init__(self,lib,cpu,mode):
        super().__init__(lib,cpu,0)
        assert mode in (0,1,2) and lib.begin_region95(self.handle,mode)==1
        self.mode=mode

    def read(self,end=False):
        values=(c.c_uint64*len(FIELDS))()
        assert self.lib.read_region95(self.handle,values,len(FIELDS),int(end))==1
        row=super().read(end)
        row.update(zip(FIELDS,values,strict=True))
        assert row['queries']>=row['recent_ram'] and not row['different']
        assert self.mode or not row['recent_ram']
        return row


def memory(lib,mode):
    from unicorn import (Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_PROT_READ,UC_PROT_WRITE,UC_ERR_WRITE_PROT,
                         UcError,UC_HOOK_MEM_WRITE,UC_CTL_TLB_FLUSH,UC_CTL_IO_WRITE)
    from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    pc=0x10000
    a=0x200000
    io=0x400000
    page=cpu.ctl_get_page_size()
    cpu.mem_map(pc,page)
    cpu.mem_map(a,4*page,UC_PROT_READ|UC_PROT_WRITE)
    # Load, increment, store. A separate load and store for the MMIO probe.
    code=pack('<5I',0xe5910000,0xe2800001,0xe5810000,0xe2522001,0x1afffffa)
    cpu.mem_write(pc,code)
    assert not lib.begin_region95(cpu._uch,3)
    counters=RegionCounts(lib,cpu,mode)
    def cycle(address,n):
        cpu.reg_write(UC_ARM_REG_R1,address)
        cpu.reg_write(UC_ARM_REG_R2,n)
        cpu.emu_start(pc,pc+len(code),count=5*n+1)
        assert cpu.reg_read(UC_ARM_REG_R2)==0
    for offset in (0,page-4,page,2*page,4*page-4):
        cycle(a+offset,16)
        assert cpu.mem_read(a+offset,4)==pack('<I',16)
    # A cached mapping must never survive protection changes or remapping.
    cpu.mem_protect(a+page,page,UC_PROT_READ)
    try:
        cycle(a+page,1)
    except UcError as e:
        assert e.errno==UC_ERR_WRITE_PROT
    else:
        raise AssertionError('store accepted by read-only region')
    assert cpu.mem_read(a+page,4)==pack('<I',16)
    cpu.mem_unmap(a+page,page)
    cpu.mem_map(a+page,page,UC_PROT_READ|UC_PROT_WRITE)
    cycle(a+page,7)
    assert cpu.mem_read(a+page,4)==pack('<I',7)
    # Check the actual access callback and both MMIO directions in order.
    entries=[]
    def read(guest,offset,size,unused):
        entries.append(('read',offset,size))
        return 70
    def write(guest,offset,size,value,unused):
        entries.append(('write',offset,size,value))
    cpu.mmio_map(io,page,read,None,write,None)
    cycle(io+16,3)
    assert entries==[('read',16,4),('write',16,4,71)]*3
    cpu.ctl(UC_CTL_TLB_FLUSH,UC_CTL_IO_WRITE)
    hits=[]
    handle=cpu.hook_add(UC_HOOK_MEM_WRITE,
                        lambda u,t,p,s,v,d:hits.append((p,s,v)),begin=a,end=a+page-1)
    cpu.ctl_flush_tb()
    cycle(a,8)
    assert hits==[(a,4,x) for x in range(17,25)]
    cpu.hook_del(handle)
    cpu.ctl_flush_tb()
    # Ordinary writes, opposite sides of an allocation boundary and MMIO
    # must still be correct after all transitions in this CPU.
    cycle(a,4)
    assert len(hits)==8 and cpu.mem_read(a,4)==pack('<I',28)
    assert cpu.mem_read(a+page-4,4)==pack('<I',16)
    cycle(io+4,1)
    assert entries[-2:]==[('read',4,4),('write',4,4,71)]
    assert cpu.reg_read(UC_ARM_REG_R0)==71
    counter=counters.read(True)
    assert counter['queries'] and bool(counter['recent_ram'])==bool(mode)
    return counter


def timing(lib,mode):
    from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
    from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(0x10000,4096)
    cpu.mem_map(0x40000,4096)
    # One million writes to a data word in a RAM region. Keep the normal
    # executable-page invalidation checks active on every guest write.
    code=pack('<4I',0xe2800001,0xe5810000,0xe2522001,0x1afffffb)
    cpu.mem_write(0x10000,code)
    cpu.reg_write(UC_ARM_REG_R1,0x40000)
    cpu.reg_write(UC_ARM_REG_R2,1000000)
    observer=RegionCounts(lib,cpu,mode)
    start=perf_counter_ns()
    cpu.emu_start(0x10000,0x10000+len(code),timeout=5_000_000)
    elapsed=perf_counter_ns()-start
    r=observer.read(True)
    assert cpu.reg_read(UC_ARM_REG_R0)==1000000 and cpu.reg_read(UC_ARM_REG_R2)==0
    assert cpu.mem_read(0x40000,4)==pack('<I',1000000) and r['store_helper']==1000000
    assert r['queries']>=1000000 and (not mode or r['recent_ram']>=1000000)
    return dict(mode=mode,ms=elapsed/1e6,queries=r['queries'],recent=r['recent_ram'])


def smoke(lib):
    checks=[memory(lib,i) for i in (0,1,2)]
    assert sample(ENGINE)['trace']==TRACE
    shadow=timing(lib,1)
    tests=[timing(lib,i) for i in (0,2,2,0,0,2,2,0)]
    medians=[median(r['ms'] for r in tests if r['mode']==i) for i in (0,2)]
    print(json.dumps(dict(checks=checks,trace=TRACE,shadow=shadow,runs=tests,ms=medians),allow_nan=False))


if __name__=='__main__':
    lib=isolated(ENGINE)
    lib.begin_region95.argtypes=(c.c_void_p,c.c_uint32)
    lib.read_region95.argtypes=(c.c_void_p,c.POINTER(c.c_uint64),c.c_uint32,c.c_uint32)
    if sys.argv[1:]==['smoke']:
        smoke(lib)
    else:
        number,mode=sys.argv[1:]
        panel(lib,number,0,region_mode=int(mode))
