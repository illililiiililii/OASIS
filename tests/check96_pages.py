"""Independent PC trial for the physical translation-list cache."""
import ctypes as c
import json
from statistics import median
from struct import pack
import sys
from time import perf_counter_ns,thread_time_ns

from check92_engine import sample
from check95_tlb import Counts,TRACE,isolated,panel
from engine96_pages import FIELDS

ENGINE='pages1'


def load():
    lib=isolated(ENGINE)
    lib.begin_pages96.argtypes=(c.c_void_p,c.c_uint32)
    lib.read_pages96.argtypes=(c.c_void_p,c.POINTER(c.c_uint64),c.c_uint32,c.c_uint32)
    return lib


class PageCounts(Counts):
    def __init__(self,lib,cpu,mode):
        super().__init__(lib,cpu,0)
        assert mode in (0,1,2) and lib.begin_pages96(self.handle,mode)==1
        self.mode=mode

    def read(self,end=False):
        values=(c.c_uint64*len(FIELDS))()
        assert self.lib.read_pages96(self.handle,values,len(values),int(end))==1
        row=super().read(end)
        row.update(zip(FIELDS,values,strict=True))
        assert not row['different'] and row['requests']<=row['store_helper']
        assert row['requests']==row['fresh']+row['recent']+row['resident']
        assert row['checked']+row['avoided']==row['fresh']+row['recent']
        assert self.mode or not row['requests']
        assert self.mode==1 or not row['checked']
        assert self.mode==2 or not row['avoided']
        return row


def unit(lib,mode,alias=False):
    from unicorn import (Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_PROT_ALL,UC_TLB_VIRTUAL,UC_HOOK_TLB_FILL)
    from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_R5
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    unit=cpu.ctl_get_page_size()
    entry=0x10000
    target=0x30000
    fetch=0x50000 if alias else target
    cpu.mem_map(entry,unit)
    cpu.mem_map(target,unit)
    if alias:
        cpu.ctl_set_tlb_mode(UC_TLB_VIRTUAL)
        def translate(u,address,access,item,_):
            item.paddr=target if address==fetch else address
            item.perms=UC_PROT_ALL
            return True
        cpu.hook_add(UC_HOOK_TLB_FILL,translate)
    cpu.mem_write(target+4,pack('<I',0xe12fff1e))
    # Write an ARM instruction and execute it through the same or a second
    # VA before writing again. Do not flush the translation between writes.
    program=pack('<10I',0xe5810000,0xe12fff35,0xe1530004,0x1a000004,
                 0xe2800001,0xe2844001,0xe2522001,0x1afffff7,0xea000000,0xe3a04000)
    cpu.mem_write(entry,program)
    for reg,value in [(UC_ARM_REG_R0,0xe3a03001),(UC_ARM_REG_R1,target),(UC_ARM_REG_R2,64),
                      (UC_ARM_REG_R4,1),(UC_ARM_REG_R5,fetch)]:
        cpu.reg_write(reg,value)
    check=PageCounts(lib,cpu,mode)
    cpu.emu_start(entry,entry+len(program),timeout=2_000_000)
    assert [cpu.reg_read(r) for r in (UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4)]==[0,64,65]
    assert cpu.mem_read(target,4)==pack('<I',0xe3a03040)
    row=check.read(True)
    if mode:
        assert row['published']>=1 and row['resident']>=63
    return row


def timing(lib,mode):
    from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
    from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2
    u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    u.mem_map(0x10000,4096)
    u.mem_map(0x40000,4096)
    u.mem_write(0x10000,pack('<4I',0xe2800001,0xe5810000,0xe2522001,0x1afffffb))
    u.reg_write(UC_ARM_REG_R1,0x40000)
    u.reg_write(UC_ARM_REG_R2,1000000)
    ob=PageCounts(lib,u,mode)
    start,thread=perf_counter_ns(),thread_time_ns()
    u.emu_start(0x10000,0x10010,timeout=5_000_000)
    elapsed,spent=perf_counter_ns()-start,thread_time_ns()-thread
    r=ob.read(True)
    assert u.reg_read(UC_ARM_REG_R0)==1000000 and u.reg_read(UC_ARM_REG_R2)==0
    assert u.mem_read(0x40000,4)==pack('<I',1000000) and r['store_helper']==1000000
    assert r['recent']==999999*int(mode>0) and r['avoided']==1000000*int(mode==2)
    return dict(mode=mode,wall_ms=elapsed/1e6,thread_ms=spent/1e6,counts=r)


def smoke(lib):
    code=[unit(lib,mode,alias) for mode in range(3) for alias in (False,True)]
    assert sample(ENGINE)['trace']==TRACE
    for m in (0,1,2):
        timing(lib,m)
    runs=[timing(lib,m) for m in (0,2,2,0,2,0,0,2)]
    return dict(code=code,runs=runs,
                median_ms=[median(r['wall_ms']for r in runs if r['mode']==i) for i in (0,2)])


if __name__=='__main__':
    lib=load()
    if sys.argv[1:]==['smoke']:
        print(json.dumps(smoke(lib),allow_nan=False))
    else:
        number,mode=sys.argv[1:]
        panel(lib,number,0,page_mode=int(mode))
