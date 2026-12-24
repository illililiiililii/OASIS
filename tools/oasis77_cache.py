"""VID allocation and teardown fault injection in scratch ARM memory only."""
from gates45_dsp import module, STOCK, VID, call, word, REGS, UC_HOOK_CODE, UC_ARM_REG_SP, ret


def run(failure,n,*,guard=None):
    if not __debug__:raise RuntimeError("checks required")
    cpu,thunk=module(STOCK/'videodev.dll',VID)
    pool,out=0x20002000,0x20003000
    calls=[]
    failed=[]
    va=[]
    def edge(c,pc,size,_):
        if not 0x1000e000<=pc<0x1000e700:return
        name=thunk(pc)
        args=tuple(c.reg_read(r) for r in REGS)
        sp=c.reg_read(UC_ARM_REG_SP)
        calls.append(name)
        if name=='malloc':
            v=0x20005000+64*calls.count(name)
        elif name=='VirtualAllocEx':
            v=0x31000000+0x100000*len(va)
            va.append(v)
        elif name=='GetCallerProcess':v=1
        elif name in ('VirtualCopyEx','VirtualSetAttributes','VirtualFreeEx','free'):
            if name=='VirtualSetAttributes':
                assert args==(va[-1],n,4,12) and word(c,sp)==0
            if name==failure and not failed:
                failed.append(name)
                v=0
            else:v=1
        else:raise ValueError(name)
        if guard is not None:guard.api(name,args+((word(c,sp),word(c,sp+4)) if name=='VirtualCopyEx' else ()),v)
        ret(c,v)
    cpu.hook_add(UC_HOOK_CODE,edge)
    assert call(cpu,0x1000d6f0,pool,0x83600000,6<<20)==1
    results=[]
    for i in range(2):
        before=len(calls)
        ok=call(cpu,0x1000d7a0,pool,out,out+4,n)
        pa=word(cpu,out+4) if ok else 0
        if guard is not None and not guard.accept(ok,word(cpu,out),pa,n):break
        release=call(cpu,0x1000d8e4,pool,word(cpu,out)) if ok else None
        results.append((ok,hex(pa),release,calls[before:]))
        if guard is not None and not guard.release(release):break
    if guard is not None:return results
    assert failed==([failure] if failure else [])
    assert len(va)==2 and va[0]!=va[1]
    if failure=='VirtualCopyEx':
        assert results[0][:3]==(0,'0x0',None)
        assert results[0][3][-1]=='VirtualCopyEx'
        next_pa=0x83600000+((n+4095)&~4095)
    else:
        assert results[0][:3]==(1,'0x83600000',1)
        assert results[0][3]==results[1][3]
        next_pa=0x83600000
    assert results[1][:3]==(1,hex(next_pa),1)
    return results


if __name__=='__main__':
    for n in (768000,770048,829440):
        for failure in (None,'VirtualCopyEx','VirtualSetAttributes','VirtualFreeEx'):
            print(n,failure,[v[:3] for v in run(failure,n)])
