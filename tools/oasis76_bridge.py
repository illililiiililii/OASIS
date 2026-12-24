"""Stock ARM dynamic Bridge PTE builder against synthetic RAM. No hardware or OS calls."""
from gates45_dsp import (BRIDGE, STOCK, module, call, ret, put, word, EXIT, REGS, UC_HOOK_CODE,
                         UC_ARM_REG_SP, UC_ARM_REG_PC, UC_ARM_REG_LR)

DSP = 0x3064b000  # test VA, not a target address
OUTPUT = 0x8364b000
SIZE = 800*480*2


def sandbox(available=16):
    if not __debug__:
        raise ValueError('assertions required')
    cpu,_ = module(STOCK/'dsp_bridge.dll',BRIDGE)
    obj,root,leaf,counts = 0x20000100,0x20004000,0x20008000,0x20001000
    put(cpu,0x1025a2dc,obj)
    for index,v in enumerate((0,root,16384,0x22000000,leaf,16384,available,counts)):
        put(cpu,obj+4*index,v)
    bank,request,out = 0x20001080,0x20001200,0x20001300
    assert word(cpu,0x10258074)==0x1025a184
    put(cpu,0x1025a184,bank)
    return cpu,root,leaf,counts,bank,request,out


def exercise(size, available, automatic=False):
    cpu,root,leaf,counts,bank,request,out = sandbox(available)
    put(cpu,out,0x55555555)
    for i,arg in enumerate((0,OUTPUT,0 if automatic else DSP,size,0)):
        put(cpu,request+4*i,arg)
    calls,alloc,build=[],[],[]
    def track(c,pc,n,data):
        if pc==0x102566e0:
            alloc.append(c.reg_read(REGS[1]))
            ret(c,DSP)
        else:
            build.append(c.reg_read(REGS[2]))
    for pc in (0x102566e0,0x10257e74):
        cpu.hook_add(UC_HOOK_CODE,track,begin=pc,end=pc)
    def enter(c,pc,size,data):
        calls.append(tuple(c.reg_read(k) for k in REGS))
    cpu.hook_add(UC_HOOK_CODE,enter,begin=0x102586e4,end=0x102586e4)
    for reg,val in zip(REGS,(0,request,out,0)):
        cpu.reg_write(reg,val)
    cpu.reg_write(UC_ARM_REG_SP,0x2000fff0)
    cpu.reg_write(UC_ARM_REG_LR,EXIT)
    cpu.emu_start(0x10256174,EXIT,count=50000)
    assert cpu.reg_read(UC_ARM_REG_PC)==EXIT
    result=cpu.reg_read(REGS[0])
    assert word(cpu,bank+0x60)==1
    assert alloc==([(size+4095)&~4095] if automatic else []) and build==[size]
    assert word(cpu,out)==(DSP if result else 0x55555555)
    return result,calls,bytes(cpu.mem_read(leaf,16384)),[word(cpu,counts+i*4) for i in range(2)],bytes(cpu.mem_read(root,16384))


def verify_stock():
    """Replay the actual pool request shapes, not the frame-sized counterexample."""
    from struct import pack_into
    cpu,root,leaf,counts,bank,request,out = sandbox()
    expected = bytearray(16384)
    ranges = [(0x82800000,14),(0x83600000,6),(0x84000000,8)]
    bookkeeping = []
    def intercept(c,pc,n,data):
        bookkeeping.append(c.reg_read(REGS[1]))
        ret(c,0)  # allocator has no real VA pool behind it in this test

    cpu.hook_add(UC_HOOK_CODE,intercept,begin=0x102569b4,end=0x102569b4)

    def verify_tables():
        assert cpu.mem_read(root,16384)==expected and not any(cpu.mem_read(leaf,16384))
        assert not any(cpu.mem_read(counts,64))
        assert word(cpu,bank+0x60)==1
        put(cpu,bank+0x60,0)

    for pa,mib in ranges:
        for i,v in enumerate((0,pa,pa,mib<<20,0x44)):
            put(cpu,request+4*i,v)
        assert call(cpu,0x10256174,0,request,out)==1 and word(cpu,out)==pa
        for offset in range(mib):
            addr = pa+(offset<<20)
            pack_into('<I',expected,4*(addr>>20),addr|0x20002)
        verify_tables()

    # A page-rounded picture inside a live section cannot be detached separately.
    # Even a rejected page operation reached allocator bookkeeping. Never free by inference.
    for addr,n in ((OUTPUT,770048),(0x84177000,829440)):
        put(cpu,request+8,addr)
        put(cpu,request+12,n)
        assert call(cpu,0x102561b8,0,request)==0 and bookkeeping[-1]==addr
        verify_tables()
    for pa,mib in reversed(ranges):
        put(cpu,request+8,pa)
        put(cpu,request+12,mib<<20)
        assert call(cpu,0x102561b8,0,request)==1 and bookkeeping[-1]==pa
        start = 4*(pa>>20)
        expected[start:start+4*mib] = bytes(4*mib)
        verify_tables()
    assert not any(expected) and len(bookkeeping)==5
    print('28 sections, 2 rejected subranges reached VA bookkeeping, 3 full unmaps')


def verify():
    from struct import pack_into
    for size,available,first,second,success in (
            (SIZE,16,181,6,0),(SIZE+2048,16,181,7,1),
            (SIZE+2048,1,181,0,0),(SIZE+2048,0,0,0,0)):
        for auto in (False,True):
            result,calls,leaves,counts,root=exercise(size,available,auto)
            assert result==success and counts==[first,second]
            # Compare all bytes, including unused entries in both scratch tables.
            expected=bytearray(16384)
            top=bytearray(16384)
            for i,count in enumerate(counts):
                if count:
                    pack_into('<I',top,4*((DSP>>20)+i),0x22000001+i*1024)
            for page in range(sum(counts)):
                pa=OUTPUT+page*4096
                large=0x83650000<=pa<0x83700000
                entry=((pa&~65535)|0x801) if large else (pa|0x802)
                pack_into('<I',expected,4*(75+page),entry)
            assert leaves==expected and root==top
            # One root link per populated leaf, then 5 small and 11 large
            # mappings for the first table and only small ones in the second.
            sizes = ([1024]+[4096]*5+[65536]*11 if first else [])
            if second:
                sizes += [1024]+[4096]*second
            assert [c[3] for c in calls]==sizes
            print('auto' if auto else 'fixed',size,available,'ok',result,'entries',counts)


if __name__=='__main__':
    verify()
    verify_stock()
