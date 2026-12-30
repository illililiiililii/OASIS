"""Validate the isolated tag candidate with live hook and mapping changes."""
import ctypes as c
import json
from struct import pack

from check96_pages import load,PageCounts


def exercise(lib,mode,hook):
    from unicorn import (Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_PROT_READ,UC_PROT_WRITE,
                         UC_HOOK_MEM_WRITE,UC_HOOK_MEM_READ,UC_HOOK_MEM_READ_AFTER,
                         UC_ERR_WRITE_PROT,UC_ERR_WRITE_UNMAPPED,UcError)
    from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1
    u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    pc,base,dev=0x10000,0x20000,0x50000
    page=u.ctl_get_page_size()
    u.mem_map(pc,page)
    u.mem_map(base,2*page)
    u.mem_write(pc,pack('<2I',0xe5810000,0xe5910000))
    tracker=PageCounts(lib,u,mode)
    touched=[]
    def cycle(address,val):
        u.reg_write(UC_ARM_REG_R0,val)
        u.reg_write(UC_ARM_REG_R1,address)
        u.emu_start(pc,pc+8,count=3)
        assert u.reg_read(UC_ARM_REG_R0)==val
    for v in range(16):
        cycle(base,v)
    warm=tracker.read()
    assert warm['avoided']==16*int(mode==2)
    assert warm['checked']==16*int(mode==1)
    types=[UC_HOOK_MEM_WRITE,UC_HOOK_MEM_READ,UC_HOOK_MEM_READ_AFTER]
    def record(u,t,a,n,v,d):
        touched.append([t,a,n])
    if hook==2:
        from unicorn.unicorn_py3.unicorn import HOOK_MEM_ACCESS_CFUNC
        handle=c.c_size_t()
        cb=HOOK_MEM_ACCESS_CFUNC(record)
        assert lib.uc_hook_add(u._uch,c.byref(handle),types[hook],cb,None,base,base+3)==0
        u._callbacks[handle.value]=cb
        key=handle.value
    else:
        key=u.hook_add(types[hook],record,begin=base,end=base+3)
    for v in range(8):
        cycle(base,v+20)
        cycle(base+page,v+40)
    assert len(touched)==8 and all(row[1:]==[base,4] for row in touched)
    assert tracker.read()['requests']==warm['requests']
    u.hook_del(key)
    cycle(base,0x12344321)
    assert len(touched)==8
    cycle(base+page-1,0x12abcdef)
    assert u.mem_read(base+page-1,4)==pack('<I',0x12abcdef)
    io=[]
    def io_write(u,a,n,v,d):
        io.append(['w',a,n,v])
    def io_read(u,a,n,d):
        io.append(['r',a,n])
        return io[-2][-1]
    u.mmio_map(dev,page,io_read,None,io_write,None)
    before=tracker.read()['requests']
    for i in range(3):
        cycle(dev+8,90+i)
    assert io==[r for i in range(3) for r in (['w',8,4,90+i],['r',8,4])]
    u.mem_protect(base,page,UC_PROT_READ)
    def deny(errno):
        try:
            cycle(base,0xaabbccdd)
        except UcError as err:
            assert err.errno==errno
        else:
            raise AssertionError('unexpected write')
    deny(UC_ERR_WRITE_PROT)
    assert u.mem_read(base,4)==pack('<I',0x12344321)
    u.mem_unmap(base,page)
    deny(UC_ERR_WRITE_UNMAPPED)
    u.mem_map(base,page,UC_PROT_READ|UC_PROT_WRITE)
    assert u.mem_read(base,4)==bytes(4)
    cycle(base,0xcafe1234)
    end=tracker.read(True)
    assert end['requests']==before
    return dict(touched=touched,io=io,word=u.mem_read(base,4).hex(),
                edge=u.mem_read(base+page-1,4).hex())


def run():
    lib=load()
    rows=[[exercise(lib,m,h) for h in range(3)] for m in range(3)]
    assert rows[0]==rows[1]==rows[2]
    return dict(modes=[0,1,2],matched=rows[0])


if __name__=='__main__':
    print(json.dumps(run()))
