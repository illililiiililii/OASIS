"""Full .061 ARM allocator -> pin -> rear cancellation -> return, no frames."""
from oasis37_return_arm import (C, QUERY, UNLOCK, IOCTL, SPAN, Path, pefile, vid,
    compile_probe, hashlib, pack, unpack, UC_HOOK_CODE, UC_ARM_REG_R0,
    UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_PC)

LOCK = 0x2d300
# Deliberate test sentinel, never an SDK flag for real CE.
CODE = C.split('int probe(')[0] + """
#define LOCKFLAG_WRITE 0x1357
#include "../ce_vid_acquire.h"
int probe(unsigned page,unsigned bytes) {
    OASISPool pool={0};
    OASISVidBacking b={0};
    OASISFrame frame;
    if (!pool_claim(&pool,1,0x20000000,1)) return 10;
    if (!pool_acquire_vid061(&pool,pool.lease.key,&b,bytes,page,8,&frame)) {
        if (pool.lease.state==I30_ALLOCATING) return 2;
        return pool.lease.state==I30_QUARANTINE ? 3:11;
    }
    if (pool.lease.state!=I30_BOUND || b.in.count!=75 || b.out.count!=188 ||
        pool_acquire_vid061(&pool,frame.key,&b,bytes,page,8,&frame)) return 12;
    lease_block(&pool.lease,I30_REAR,1);
    if (!pool_return_vid061(&pool,&frame,&b.in,&b.out,8)) return 4;
    return pool.lease.state==I30_FREE && pool.released==3 ? 1:13;
}
"""


def exercise(cpu,pc,image,fault):
    driver=vid.Trial(image,None)
    spans,locks,frees={},set(),[]
    def api(cpu,addr,size,unused):
        a,b,c,d=map(cpu.reg_read,vid.REGS)
        if addr==IOCTL:
            assert (a,d)==(vid.HANDLE,12) and b in (vid.ALLOC,vid.FREE)
            va,pa,n=unpack('<3I',cpu.mem_read(c,12))
            vid.BYTES=n
            if b==vid.ALLOC:
                assert not va and not pa and n==(SPAN if spans else 75*4096)
                if spans and fault=='copy':
                    driver.fault='VirtualCopyEx'
                ok,va,pa=driver.ioctl(b)
                if ok:
                    if fault=='alias' and spans:
                        pa=vid.PA
                    spans[va]=n
                    cpu.mem_write(c,pack('<3I',va,pa,n))
            else:
                assert va not in locks and n==spans[va] and pa==driver.reserved[va]
                frees.append(va)
                if fault=='unmap':
                    driver.fault='VirtualFreeEx'
                ok=driver.ioctl(b,va,pa)[0]
                assert ok
        elif addr==QUERY:
            assert a in spans and c==28
            live=a in driver.reserved
            cpu.mem_write(b,pack('<7I',a,a if live else 0,0,spans[a],
                                 0x1000 if live else 0x10000,4,0))
            ok=28
        elif addr==LOCK:
            assert b==spans[a] and d==0x1357 and a not in locks
            ok=int(not (locks and fault=='pin'))
            if ok:
                v=[(driver.reserved[a]+j*4096)>>8 for j in range(b//4096)]
                if locks and fault=='partial':
                    v.pop()
                if locks and fault=='middle':
                    v[91]+=16
                cpu.mem_write(c,pack('<%dI'%len(v),*v))
                locks.add(a)
        else:
            assert addr==UNLOCK and a in locks and b==spans[a]
            locks.remove(a)
            ok=1
        cpu.reg_write(UC_ARM_REG_R0,ok)
        cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))

    hooks=[cpu.hook_add(UC_HOOK_CODE,api,begin=a,end=a) for a in (LOCK,QUERY,UNLOCK,IOCTL)]
    try:
        cpu.reg_write(vid.REGS[0],8192 if fault=='page' else 4096)
        cpu.reg_write(vid.REGS[1],307201 if fault=='au' else 307200)
        cpu.reg_write(UC_ARM_REG_SP,0x2fff0)
        cpu.reg_write(UC_ARM_REG_LR,0x2fff8)
        cpu.emu_start(pc,0x2fff8,count=250000)
        assert cpu.reg_read(UC_ARM_REG_PC)==0x2fff8
        rc=cpu.reg_read(UC_ARM_REG_R0)
        expected={'page':2,'au':2,'clean':1,'unmap':4}.get(fault,3)
        assert rc==expected,(fault,rc)
        if rc==1:
            assert not locks and not driver.reserved and frees==[vid.VA+vid.STEP,vid.VA]
            assert driver.nodes()==[(vid.PA,vid.TOTAL,0)]
        elif rc==4:
            assert frees==[vid.VA+vid.STEP] and locks=={vid.VA} and len(driver.reserved)==2
        else:
            assert not locks and not frees
            if rc==2:
                assert not driver.reserved
        print(fault,rc,'allocated',len(spans),'still locked',len(locks),'free calls',len(frees))
    finally:
        for h in hooks:
            cpu.hook_del(h)


def main():
    raw=Path('D:/gd13my-h264-neon/build/ti-codec-static/rom/videodev.dll').read_bytes()
    if not __debug__ or hashlib.sha256(raw).hexdigest()!=vid.PIN:
        raise ValueError('need assertions and pinned .061 driver')
    image=pefile.PE(data=raw,fast_load=True).get_memory_mapped_image()
    cpu,pc=compile_probe(CODE,flags=tuple(f'-Wl,--defsym,{k}={v}' for k,v in (
        ('VirtualQuery',QUERY),('UnlockPages',UNLOCK),('DeviceIoControl',IOCTL),('LockPages',LOCK))))
    original=vid.BYTES
    try:
        for fault in ('page','au','copy','alias','pin','partial','middle','unmap','clean'):
            exercise(cpu,pc,image,fault)
    finally:
        vid.BYTES=original


if __name__=='__main__':
    main()
