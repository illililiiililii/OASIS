"""Exercise real ARM reader and stock inflate with serialized CAS interleavings."""
import json
from struct import pack,unpack
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP
from oasis_delta27_arm import run


def test(u,pc,reader,out,target,faults,activity,paired=False):
    slot,req,stub=0x35000,0x35100,0x35200
    checks=0
    def get(addr):
        return unpack('<I',u.mem_read(addr,4))[0]
    def put(addr,v):
        u.mem_write(addr,pack('<I',v))
    def cas(cpu,address,size,unused):
        ptr,exchange,expected=[cpu.reg_read(UC_ARM_REG_R0+i) for i in range(3)]
        assert ptr==slot
        prior=get(ptr)
        if prior==expected: put(ptr,exchange)
        cpu.reg_write(UC_ARM_REG_R0,prior)
        cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))
    u.hook_add(UC_HOOK_CODE,cas,begin=stub,end=stub)
    def op(kind,epoch,n=0,owner=13,want=None,source=reader):
        nonlocal checks
        u.mem_write(req,pack('<7I',kind,owner,epoch,n,source,out,0xffffffff))
        for i,v in enumerate([slot,req,stub]): u.reg_write(UC_ARM_REG_R0+i,v)
        u.reg_write(UC_ARM_REG_SP,0x2fff0)
        u.reg_write(UC_ARM_REG_LR,0x2fff8)
        u.emu_start(pc,0x2fff8,count=40000000)
        assert u.reg_read(UC_ARM_REG_PC)==0x2fff8
        assert u.reg_read(UC_ARM_REG_R0)==int(want is not None)
        assert get(req+24)==(want or 0)
        checks+=1
    if paired:
        op(1,0)
        faults.add('read')
        op(6,0,44)
        faults.clear()
        op(6,0,44,want=1)
        assert u.mem_read(out,44)==target[:44]
        op(6,0,44)
        op(1,1,owner=14)
        op(1,1,source=reader+4)
        op(7,0)
        op(7,1,want=0)
        op(1,1)
        op(6,0,44,want=2)
        op(1,1)
        op(1,2,want=2)
        op(7,2)
        op(5,2,source=reader+4)
        op(3,2,32764,want=32764)
        op(2,2,32,want=32)
        assert u.mem_read(out,32)==target[32764:32796]
        put(slot,1)
        op(5,2)
        put(slot,0)
        op(4,2,want=32796)
        op(5,2,want=0)
        op(2,2,32)
        put(slot+4,0xffffffff)
        op(6,0,44)
        print(json.dumps(dict(paired=True,checks=checks,**activity)))
        return
    op(6,0,43)
    op(6,1,44)
    put(slot,1)
    op(6,0,44)
    assert get(slot)==1
    put(slot,0)
    faults.add('read')
    op(6,0,44)
    assert not any(get(slot+i) for i in range(0,20,4)) and not get(reader+24)
    faults.clear()
    op(6,0,44,want=44)
    assert u.mem_read(out,44)==target[:44] and not get(reader+24)
    assert not any(get(slot+i) for i in range(0,20,4))
    op(1,0,want=1)
    op(6,0,44)
    op(1,0)
    op(3,1,32764,want=32764)
    op(2,1,32,want=32)
    assert u.mem_read(out,32)==target[32764:32796]
    op(4,1,want=32796)
    op(5,1,owner=14)
    put(slot,1)
    for k in range(1,6):
        op(k,1,12)
        assert get(slot)==1
    put(slot,0)
    op(4,1,want=32796)
    op(3,1,0xffffffff)
    op(2,1,0xffffffff)
    op(4,1,want=32796)
    op(2,1,1,want=1)
    assert get(reader+24)
    cached=get(reader+24)
    op(6,0,44,owner=14)
    assert get(reader+24)==cached
    op(5,1,want=0)
    assert not get(reader+24)
    op(1,0,want=2)
    for k in range(2,6): op(k,1,12)
    faults.add('read')
    op(2,2,16)
    op(4,2,want=0)
    faults.clear()
    op(2,2,16,want=16)
    assert u.mem_read(out,16)==target[:16]
    op(5,2,want=0)
    put(slot+4,0xffffffff)
    op(1,0)
    assert not get(slot) and not get(slot+16)
    print(json.dumps(dict(checks=checks,cas='serialized fixture',wrap_rejected=True,
                          closed_cache_reset=True,**activity)))


if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--pair']:
        run(lambda *args:test(*args,paired=True),handles='pair')
    else:
        run(test,handles=True)
