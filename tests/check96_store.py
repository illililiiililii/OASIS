"""No devices attached. Validate ARM writes and invalidation before PC50 trials."""
import ctypes as c
import json
from statistics import median
from struct import pack
import sys
from time import perf_counter_ns,thread_time_ns

from check92_engine import sample
from check95_tlb import Counts,TRACE,isolated,panel
from engine96_store import FIELDS

ENGINE='store1'


class StoreCounts(Counts):
    def __init__(self,lib,cpu,mode):
        super().__init__(lib,cpu,0)
        assert mode in (0,1) and lib.begin_store96(self.handle,mode)==1
        self.mode=mode

    def read(self,end=False):
        values=(c.c_uint64*len(FIELDS))()
        assert self.lib.read_store96(self.handle,values,len(FIELDS),int(end))==1
        row=super().read(end)
        row.update(zip(FIELDS,values,strict=True))
        assert row['exec_ram']==sum(row[k] for k in FIELDS[8:11])
        assert row['avoided']<=row['exec_ram']-row['resident']
        assert self.mode or not row['avoided']
        assert sum(row[k] for k in FIELDS[:3])<=row['store_helper']
        return row


def exercise(lib,mode,hook=None):
    from unicorn import (Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_MEM_INVALID,UC_HOOK_MEM_WRITE,
                         UC_HOOK_MEM_READ,UC_HOOK_MEM_READ_AFTER,UC_PROT_READ,UC_PROT_WRITE,
                         UcError,UC_ERR_WRITE_PROT)
    from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    page=cpu.ctl_get_page_size()
    pc,data,io=0x10000,0x200000,0x400000
    cpu.mem_map(pc,page)
    cpu.mem_map(data,4*page)
    code=pack('<5I',0xe5910000,0xe2800001,0xe5810000,0xe2522001,0x1afffffa)
    cpu.mem_write(pc,code)
    trace=[]
    def bad(u,t,a,n,v,d):
        trace.append(('invalid',a,n))
        return False
    cpu.hook_add(UC_HOOK_MEM_INVALID,bad)
    hooks=dict(hook_write=UC_HOOK_MEM_WRITE,hook_read=UC_HOOK_MEM_READ,hook_after=UC_HOOK_MEM_READ_AFTER)
    if hook=='hook_after':
        # In the pinned 2.1.4 Python wrapper READ_AFTER has no dispatcher.
        from unicorn.unicorn_py3.unicorn import HOOK_MEM_ACCESS_CFUNC
        handle=c.c_size_t()
        cb=HOOK_MEM_ACCESS_CFUNC(lambda u,t,a,n,v,d:trace.append((hook,a,n)))
        assert lib.uc_hook_add(cpu._uch,c.byref(handle),hooks[hook],cb,None,
                               data+page,data+page+3)==0
        cpu._callbacks[handle.value]=cb
    elif hook:
        cpu.hook_add(hooks[hook],lambda u,t,a,n,v,d:trace.append((hook,a,n)),
                     begin=data+page,end=data+page+3)
    cnt=StoreCounts(lib,cpu,mode)
    def cycle(a,n):
        cpu.reg_write(UC_ARM_REG_R1,a)
        cpu.reg_write(UC_ARM_REG_R2,n)
        cpu.emu_start(pc,pc+20,count=5*n+1)
        assert cpu.reg_read(UC_ARM_REG_R2)==0
    cycle(data,4096)
    assert not trace and cpu.mem_read(data,4)==pack('<I',4096)
    r=cnt.read()
    if hook:
        assert r[hook] and not r['avoided']
    else:
        assert not any(r[k] for k in hooks)
        assert bool(r['avoided'])==bool(mode)
    cycle(data+page,4)
    assert trace==([(hook,data+page,4)]*4 if hook else [])
    io_trace=[]
    def read(u,offset,size,d):
        io_trace.append(('r',offset,size))
        return 70
    def write(u,offset,size,v,d):
        io_trace.append(('w',offset,size,v))
    cpu.mmio_map(io,page,read,None,write,None)
    cycle(io+16,3)
    assert io_trace==[('r',16,4),('w',16,4,71)]*3
    cpu.mem_protect(data+2*page,page,UC_PROT_READ)
    try:
        cycle(data+2*page,1)
    except UcError as exc:
        assert exc.errno==UC_ERR_WRITE_PROT
    else:
        raise AssertionError('read-only store')
    assert trace[-1]==('invalid',data+2*page,4)
    assert cpu.mem_read(data+2*page,4)==bytes(4)
    cpu.mem_unmap(data+2*page,page)
    cpu.mem_map(data+2*page,page,UC_PROT_READ|UC_PROT_WRITE)
    cycle(data+2*page,4)
    assert cpu.mem_read(data+2*page,4)==pack('<I',4)
    # The guest turns a previously empty data page into translated code,
    # then overwrites that code with no host flush. A block stays hot across
    # iterations unless the physical invalidation path sees the new word.
    target=data+3*page
    from unicorn.arm_const import UC_ARM_REG_R4
    cpu.mem_write(target+4,pack('<I',0xe12fff1e))  # bx lr
    test=pc+64
    # str r0,[r1] / blx r1 / cmp r3,r4 / bne fail / add / add /
    # subs / bne start / b done / fail: mov r4,#0
    instructions=pack('<10I',0xe5810000,0xe12fff31,0xe1530004,0x1a000004,
                      0xe2800001,0xe2844001,0xe2522001,0x1afffff7,0xea000000,0xe3a04000)
    cpu.mem_write(test,instructions)
    cpu.reg_write(UC_ARM_REG_R0,0xe3a03001)
    cpu.reg_write(UC_ARM_REG_R1,target)
    cpu.reg_write(UC_ARM_REG_R2,64)
    cpu.reg_write(UC_ARM_REG_R4,1)
    cpu.emu_start(test,test+len(instructions),timeout=2_000_000)
    assert cpu.reg_read(UC_ARM_REG_R3)==64 and cpu.reg_read(UC_ARM_REG_R4)==65
    assert cpu.reg_read(UC_ARM_REG_R2)==0
    final=cnt.read(True)
    assert final['resident']>=63
    return dict(mode=mode,hook=hook,ram=r,total=final)


def timing(lib,mode):
    from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
    from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2
    u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    u.mem_map(0x10000,4096)
    u.mem_map(0x40000,4096)
    u.mem_write(0x10000,pack('<4I',0xe2800001,0xe5810000,0xe2522001,0x1afffffb))
    u.reg_write(UC_ARM_REG_R1,0x40000)
    u.reg_write(UC_ARM_REG_R2,1000000)
    ob=StoreCounts(lib,u,mode)
    start,thread=perf_counter_ns(),thread_time_ns()
    u.emu_start(0x10000,0x10010,timeout=5_000_000)
    elapsed,spent=perf_counter_ns()-start,thread_time_ns()-thread
    r=ob.read(True)
    assert u.reg_read(UC_ARM_REG_R0)==1000000 and u.reg_read(UC_ARM_REG_R2)==0
    assert u.mem_read(0x40000,4)==pack('<I',1000000) and r['store_helper']==1000000
    assert r['avoided']==mode*1000000
    return dict(mode=mode,wall_ms=elapsed/1e6,thread_ms=spent/1e6,counts=r)


def smoke(lib):
    tests=[exercise(lib,mode,hook) for mode in (0,1)
           for hook in (None,'hook_read','hook_after','hook_write')]
    assert sample(ENGINE)['trace']==TRACE
    timing(lib,0)
    timing(lib,1)
    runs=[timing(lib,m) for m in (0,1,1,0,0,1,1,0)]
    return dict(tests=tests,trace=TRACE,runs=runs,
                median_ms=[median(r['wall_ms'] for r in runs if r['mode']==i) for i in (0,1)])


def load():
    lib=isolated(ENGINE)
    lib.begin_store96.argtypes=(c.c_void_p,c.c_uint32)
    lib.read_store96.argtypes=(c.c_void_p,c.POINTER(c.c_uint64),c.c_uint32,c.c_uint32)
    return lib


if __name__=='__main__':
    lib=load()
    if sys.argv[1:]==['smoke']:
        print(json.dumps(smoke(lib),allow_nan=False))
    else:
        number,mode=sys.argv[1:]
        panel(lib,number,0,store_mode=int(mode))
