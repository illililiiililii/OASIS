"""Run stock .061 Bridge in isolated Unicorn RAM. Never reclaim an OS allocation."""
from struct import unpack_from
from oasis76_bridge import (DSP, OUTPUT, SIZE, sandbox, put, word, ret, EXIT, REGS,
                            UC_HOOK_CODE, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC)


def owned_prefix(base, mapped, addr, pa, length):
    """Reject holes, unrelated changes, overwritten entries and mismatched counters."""
    expected_root, expected_leaf, count = bytearray(base[0]),bytearray(base[1]),list(base[2])
    from struct import pack_into
    pages=0
    for i in range((length+4095)//4096):
        va=addr+i*4096
        index=(va>>20)*4
        key=unpack_from('<I',mapped[0],index)[0]
        if not key:break
        table,extra=divmod(key-0x22000001,1024)
        if extra or not 0<=table<len(count):raise ValueError('foreign table')
        if unpack_from('<I',expected_root,index)[0] not in (0,key):raise ValueError('changed table')
        offset=table*1024+((va>>12)&255)*4
        desc=unpack_from('<I',mapped[1],offset)[0]
        if not desc:break
        physical=pa+i*4096
        if desc not in (physical|0x802,(physical&~65535)|0x801):
            raise ValueError('unexpected translation')
        if desc&3==1 and (va&65535)!=(physical&65535):
            raise ValueError('unaligned large page')
        if unpack_from('<I',expected_leaf,offset)[0]:raise ValueError('existing mapping')
        pack_into('<I',expected_root,index,key)
        pack_into('<I',expected_leaf,offset,desc)
        count[table]+=1
        pages+=1
    if (expected_root,expected_leaf,tuple(count))!=mapped:raise ValueError('nonlocal delta')
    for i in range(pages):
        va=addr+i*4096
        key=unpack_from('<I',mapped[0],(va>>20)*4)[0]
        offset=key-0x22000001+((va>>12)&255)*4
        desc=unpack_from('<I',mapped[1],offset)[0]
        if desc&3==1:
            pos=offset&~63
            if (va&~65535)<addr or (va|65535)>=addr+pages*4096 or mapped[1][pos:pos+64]!=desc.to_bytes(4,'little')*16:
                raise ValueError('partial large page')
    return pages*4096


def run(n,avail,blind=False,neighbour=False,auto=False,*,guard=None):
    cpu,root,leaf,counts,bank,request,out = sandbox(avail)
    log=[]
    def hook(c,pc,n,data):
        if pc==0x102566e0:ret(c,DSP)
        else:
            log.append((c.reg_read(REGS[1]),sum(snapshot()[2])))
            ret(c,0)
    for pc in (0x102566e0,0x102569b4):
        cpu.hook_add(UC_HOOK_CODE,hook,begin=pc,end=pc)
    def invoke(pc,addr,size):
        for i,v in enumerate((0,OUTPUT+(addr-DSP) if addr else OUTPUT,addr,size,0)):
            put(cpu,request+4*i,v)
        put(cpu,bank+0x60,0)
        for reg,arg in zip(REGS,(0,request,out,0)):cpu.reg_write(reg,arg)
        cpu.reg_write(UC_ARM_REG_SP,0x2000fff0)
        cpu.reg_write(UC_ARM_REG_LR,EXIT)
        cpu.emu_start(pc,EXIT,count=50000)
        assert cpu.reg_read(UC_ARM_REG_PC)==EXIT and word(cpu,bank+0x60)==1
        return cpu.reg_read(REGS[0])
    def snapshot():
        return (bytes(cpu.mem_read(root,16384)),bytes(cpu.mem_read(leaf,16384)),tuple(word(cpu,counts+4*i) for i in range(16)))
    if neighbour:assert invoke(0x10256174,DSP-8192,4096)==1
    base=snapshot()
    put(cpu,out,0x55555555)
    ok=invoke(0x10256174,0 if auto else DSP,n)
    mapped=snapshot()
    if guard is not None:
        if blind:raise ValueError('blind recovery')
        return guard.rollback(base,mapped,snapshot,invoke,log,n,auto,ok,word(cpu,out))
    extent=owned_prefix(base,mapped,DSP,OUTPUT,n)
    if not extent:
        assert base==mapped and not log and not ok
        return (ok,0,None,True,0)
    assert word(cpu,out)==(DSP if ok else 0x55555555)
    span=(n+4095)&~4095 if blind else extent
    removed=invoke(0x102561b8,DSP,span)
    after=snapshot()
    assert log==[(DSP,sum(after[2]))]
    return (ok,extent//4096,removed,after==base,sum(after[2])-sum(base[2]))


def verify():
    cases=0
    for auto in (False,True):
        for neighbour in (False,True):
            for size,available,blind,expected in (
                (SIZE,16,True,(0,187,0,False,6)),
                (SIZE,16,False,(0,187,1,True,0)),
                (770048,1,True,(0,181,0,True,0)),
                (770048,1,False,(0,181,1,True,0)),
                (770048,16,False,(1,188,1,True,0))):
                assert run(size,available,blind,neighbour,auto)==expected
                cases+=1
        assert run(770048,0,auto=auto)==(0,0,None,True,0)
        cases+=1
    return cases


if __name__=='__main__':
    if not __debug__:raise RuntimeError('checks required')
    print(verify(),'stock ARM cases; physical leases released: 0')
