"""Replay allocator metadata and MMU setup in a private ARM sandbox. No device handles."""
from collections import Counter
from ast import literal_eval
import json
from struct import unpack,pack,unpack_from
from gates44_teardown import WORK,OUT,DMB,VID,module,checked,general
from unicorn import UC_HOOK_CODE,UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_LR)
STOCK=WORK/'astra43/stock'
BRIDGE='4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'
REGS=(UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)
EXIT=0x2000f000


def put(cpu,p,v):
    cpu.mem_write(p,pack('<I',v))


def word(cpu,p):
    return unpack('<I',cpu.mem_read(p,4))[0]


def call(cpu,pc,*args,end=EXIT):
    cpu.reg_write(UC_ARM_REG_SP,0x2000fff0)
    cpu.reg_write(UC_ARM_REG_LR,EXIT)
    for reg,arg in zip(REGS,args):cpu.reg_write(reg,arg)
    cpu.emu_start(pc,end,count=4096)
    assert cpu.reg_read(UC_ARM_REG_PC)==end
    return cpu.reg_read(UC_ARM_REG_R0)


def ret(cpu,v):
    cpu.reg_write(UC_ARM_REG_R0,v)
    cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))


def mmu():
    cpu,_=module(STOCK/'dsp_bridge.dll',BRIDGE)
    bank=0x20000100
    # Synthetic scratch register bank and sentinel for the runtime shared allocation.
    put(cpu,0x1025a184,bank)
    put(cpu,0x1025a2e8,0x21000000)
    put(cpu,0x1025a2fc,0x83c00000)
    rows=[]
    def edge(uc,pc,size,_):
        if pc in (0x10258508,0x102582a8,0x10257b78):ret(uc,0)
        if pc==0x1025862c:
            a,b,c,d=[uc.reg_read(r) for r in REGS]
            assert a==bank and b==c
            rows.append(dict(slot=word(uc,uc.reg_read(UC_ARM_REG_SP)+4),
                             address='dynamic_128K_base' if b==0x21000000 else hex(b),code=d))
    def record(uc,access,addr,size,value,_):
        if addr==bank+0x54 and value==1:
            assert word(uc,bank+0x58)&0xfffff000==word(uc,bank+0x5c)&0xfffff000
            rows[-1]['commit_to_scratch']=True
    cpu.hook_add(UC_HOOK_CODE,edge)
    cpu.hook_add(UC_HOOK_MEM_WRITE,record)
    call(cpu,0x10257200)
    assert [x['slot'] for x in rows]==list(range(6)) and all(x['commit_to_scratch'] for x in rows)
    return rows


def allocation():
    cpu,thunk=module(STOCK/'videodev.dll',VID)
    allocs=[]
    api=[]
    def edge(uc,pc,size,_):
        if not 0x1000e000<=pc<0x1000e700:return
        name=thunk(pc)
        api.append(name)
        if name=='malloc':
            assert uc.reg_read(REGS[0]) in (28,44)
            allocs.append(0x20005000+len(allocs)*64)
            v=allocs[-1]
        elif name=='VirtualAllocEx':
            assert uc.reg_read(REGS[3])==0x2000
            v=0x31000000
        elif name in ('GetCallerProcess','VirtualCopyEx','VirtualSetAttributes','VirtualFreeEx','free'):
            v=1
        else:raise ValueError(name)
        ret(uc,v)
    cpu.hook_add(UC_HOOK_CODE,edge)
    dev,pool,out=0x20000100,0x20002000,0x20003000
    call(cpu,0x10008e78,dev,0x82800000,0x83600000)
    base=word(cpu,dev+0x6f4)
    assert (word(cpu,base+20),word(cpu,base+28))==(0x82800000,14<<20)
    # 14 MiB allocator. No address from the pool is mapped in this sandbox.
    def take(slot,n):
        cpu.mem_write(0x2000fff0,pack('<III',slot,2,6))
        if not call(cpu,0x10008870,dev,4096,out,n):return None
        return word(cpu,out)
    first=take(1,768000)
    second=take(2,768000)
    assert first==0x82800000 and second==0x828bc000
    before=len(api)
    assert take(3,14<<20) is None and len(api)==before
    call(cpu,0x100090ac,dev,1,2,6)
    third=take(3,768000)
    assert first==third
    call(cpu,0x100090ac,dev,3,2,6)
    call(cpu,0x100090ac,dev,2,2,6)
    assert take(4,14<<20)==first and take(5,1) is None
    assert call(cpu,0x1000d6f0,pool,0x83600000,6<<20)==1
    rows=[]
    for n in (4988704,768000):
        assert call(cpu,0x1000d7a0,pool,out,out+4,n)==1
        va,pa=word(cpu,out),word(cpu,out+4)
        assert pa==0x83600000
        before=len(api)
        assert call(cpu,0x1000d7a0,pool,out,out+4,6<<20)==0 and len(api)==before
        assert call(cpu,0x1000d8e4,pool,va)==1
        rows.append(dict(length=n,pa=hex(pa),occupied_full_size='rejected_without_OS_allocation'))
    assert call(cpu,0x1000d7a0,pool,out,out+4,(6<<20)+1)==0
    return dict(codec_pool=[hex(i) for i in (first,second,third)],whole_extent_recovered=True,
                runs=rows,mocked_calls=api)


def slots(used):
    cpu,_=module(STOCK/'videodev.dll',VID)
    ctx,dev,arg=0x20000100,0x20001000,0x20002000
    put(cpu,ctx+4,dev)
    for i in range(used):put(cpu,dev+0x4c+4*i,0x20003000)
    def edge(uc,pc,size,_):
        if pc==0x1000e668:
            assert uc.reg_read(REGS[0])==0x168
            ret(uc,0x20004000)
        elif pc==0x100096fc:ret(uc,0x20004000)
    cpu.hook_add(UC_HOOK_CODE,edge)
    call(cpu,0x1000af64,arg,ctx,end=0x1000aff0 if used<16 else 0x1000b1a4)
    result=word(cpu,arg+0x74)
    assert result==(used+1 if used<16 else 0)
    return result


def guest():
    trace=checked(WORK/'astra39/stock8.log','93274634645a7a4a63d570ad7d8766d969bb3ffca876f5d60f89ad276a327c5a')
    events=[line.split() for line in trace.decode().splitlines()]
    blocks=[unpack('<III',bytes.fromhex(row[4])) for row in events if row[2:4]==['buffer','alloc-reply']]
    assert len(blocks)==12 and all(x[1:]==(0x83600000,4988704) for x in blocks)
    cpu,_=module(OUT/'stock/GDDTDMB.exe',DMB)
    workers=[]
    def literal(pc):
        ins=word(cpu,pc)
        assert ins&0xfff0000==0x59f0000
        return word(cpu,pc+8+(ins&4095))
    assert all(literal(x)==0x1014e0 for x in (0x524a4,0x5cbd0,0x4906c,0x4cb20))
    assert all(literal(x)==0x1014a0 for x in (0x522c4,0x5cbd8,0x49090,0x4cb38))
    assert general(0xffffffff)==general(0)
    for name,entry,site,handle in [('mafThread',0x5cba4,0x51f9c,0x52494),
                                   ('armThread',0x49040,0x52008,0x52484),
                                   ('bsiThread',0x4cb1c,0x52064,0x52478)]:
        assert word(cpu,site+8+(word(cpu,site)&4095))==entry
        workers.append([name,hex(entry),hex(word(cpu,handle))])
    frames=[r for r in events if r[2:3]==['frame']]
    written=[literal_eval(' '.join(r[4:])) for r in events if r[2:3]==['written']]
    assert len(frames)==len(written)==427
    assert all(0x83600000<=int(r[4],16)<int(r[4],16)+int(r[6])<=0x83c00000 for r in frames)
    assert all(0x84000000<=int(r[5],16)<=0x84800000-168960 for r in frames)
    return dict(same_pa_replies=len(blocks),workers=workers,
                exit_flag="0x1014e0",event="0x1014a0",wait_failure_same_cleanup=True,
                input_end_exclusive=hex(max(int(r[4],16)+int(r[6]) for r in frames)),
                output_requests=Counter(r[5] for r in frames),
                store_counts=Counter(x['stores'] for x in written),
                traced_dma_bytes=sum(x['dma_bytes'] for x in written),
                posts=Counter(r[3] for r in events if r[2:3]==['post']),
                vid_open=sum(r[4:5]==['vid-open'] for r in events),
                frames=sum(r[2:3]==['frame'] for r in events))


if __name__=='__main__':
    if not __debug__:raise ValueError()
    print(json.dumps(dict(initial_mmu=mmu(),allocator=allocation(),
                          slot_for_used={n:slots(n) for n in [0,1,15,16]},trace=guest()),indent=2))
