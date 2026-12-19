"""ARM caller -> actual .061 VID allocator. Modeled OS only, no DMA or DSP."""
import hashlib
from pathlib import Path
from struct import pack, unpack

import pefile
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_R0

import oasis_vid24_faults as vid
from oasis_pages26_arm import compile_probe

SPAN = 188 * 4096
QUERY, UNLOCK, IOCTL = 0x2d000, 0x2d100, 0x2d200
C = """
#define OASIS_CE061_VM
#include "../ce_vid_return.h"
void *memset(void *p,int v,size_t n){
    for(size_t i=0;i<n;i++) ((unsigned char*)p)[i]=v;
    return p;
}
void *memcpy(void *p,const void *q,size_t n){
    for(size_t i=0;i<n;i++) ((unsigned char*)p)[i]=((const unsigned char*)q)[i];
    return p;
}
int probe(I30DspPages *in,I30DspPages *out,int submission){
    OASISPool p={0};
    OASISFrame f;
    if (!pool_claim(&p,1,0x20000000,1) ||
        !pool_bind(&p,p.lease.key,in,128,out,8,&f)) return 99;
    if (submission && !lease_submit(&p.lease,f.key,in,out,128,8)) return 98;
    /* Cancel before use or during an outstanding submission. No synthetic
       writer retirement or display completion. */
    lease_block(&p.lease,I30_REAR,1);
    if (submission && pool_return_vid061(&p,&f,in,out,8)) return 97;
    lease_block(&p.lease,I30_REAR,0);
    int ok=pool_return_vid061(&p,&f,in,out,8);
    if(pool_return_vid061(&p,&f,in,out,8)) return 96;
    if(submission) return !ok && p.lease.state==I30_DMA && in->locked && out->locked ? 2:95;
    if(in->locked || out->locked || in->pfns || out->pfns) return 94;
    if(ok) return p.lease.state==I30_FREE && p.released==3 ? 1:93;
    return p.lease.state==I30_QUARANTINE ? 0:92;
}
"""


def run(cpu, pc, image, fault):
    driver = vid.Trial(image, None)
    locks, calls = set(), []
    for i in range(2):
        ok, va, pa = driver.ioctl(vid.ALLOC)
        assert ok and driver.reserved[va] == pa
        locks.add(va)
        ptr = 0x24000 + i * 1024
        cpu.mem_write(ptr, pack('<188I', *((pa + j * 4096) >> 8 for j in range(188))))
        cpu.mem_write(0x23000 + 24*i, pack('<6I', va, pa, SPAN, 188, ptr, 1))

    def api(cpu, addr, size, unused):
        a, b, c, d = map(cpu.reg_read, vid.REGS)
        if addr == QUERY:
            assert c == 28 and a in (vid.VA, vid.VA+vid.STEP)
            live = a in driver.reserved
            state = 0x1000 if live else 0x10000
            if fault == 'reserved' and live and a not in locks:
                state = 0x2000
            cpu.mem_write(b, pack('<7I', a, a if live else 0, 0, SPAN, state, 4, 0))
            result = 28
        elif addr == UNLOCK:
            assert a in locks and b == SPAN
            result = int(fault != 'unlock')
            if result:
                locks.remove(a)
        else:
            assert addr == IOCTL and (a,b,d) == (vid.HANDLE,vid.FREE,12)
            va, pa, n = unpack('<3I',cpu.mem_read(c,12))
            assert va not in locks and driver.reserved[va] == pa and n == SPAN
            assert va == (vid.VA if calls else vid.VA + vid.STEP)
            calls.append(va)
            if fault == ('src' if va == vid.VA else 'dst'):
                driver.fault = 'VirtualFreeEx'
            result = driver.ioctl(vid.FREE,va,pa)[0]
            assert result == 1
        cpu.reg_write(UC_ARM_REG_R0,result)
        cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))

    hooks = [cpu.hook_add(UC_HOOK_CODE, api, begin=a, end=a) for a in (QUERY, UNLOCK, IOCTL)]
    try:
        for reg, value in zip(vid.REGS, (0x23000,0x23018,int(fault=='pending'))):
            cpu.reg_write(reg,value)
        cpu.reg_write(UC_ARM_REG_SP,0x2fff0)
        cpu.reg_write(UC_ARM_REG_LR,0x2fff8)
        cpu.emu_start(pc,0x2fff8,count=200000)
        assert cpu.reg_read(UC_ARM_REG_PC) == 0x2fff8
        result = cpu.reg_read(UC_ARM_REG_R0)
        expected = {'pending':(2,0,2), 'unlock':(0,0,2), 'reserved':(0,0,2),
                    'dst':(0,1,2), 'src':(0,2,1), 'clean':(1,2,0)}
        assert (result,len(calls),len(driver.reserved)) == expected[fault], (fault,result,calls)
        if fault in ('clean','src'):
            assert driver.nodes() == [(vid.PA,vid.TOTAL,0)]
        if fault == 'dst':
            assert driver.nodes()[-1] == (vid.PA+SPAN,vid.TOTAL-SPAN,0)
        print(fault, 'result',result,'stock frees',len(calls),'still mapped',len(driver.reserved))
    finally:
        for hook in hooks:
            cpu.hook_del(hook)


def main():
    raw = Path('D:/gd13my-h264-neon/build/ti-codec-static/rom/videodev.dll').read_bytes()
    if not __debug__ or hashlib.sha256(raw).hexdigest() != vid.PIN:
        raise ValueError('need assertions and original videodev')
    image = pefile.PE(data=raw, fast_load=True).get_memory_mapped_image()
    cpu, pc = compile_probe(C, flags=tuple(f'-Wl,--defsym,{k}={v}' for k,v in (
        ('VirtualQuery',QUERY), ('UnlockPages',UNLOCK), ('DeviceIoControl',IOCTL))))
    original = vid.BYTES
    try:
        vid.BYTES = SPAN
        for fault in ('pending','unlock','reserved','dst','src','clean'):
            run(cpu, pc, image, fault)
    finally:
        vid.BYTES = original


if __name__ == '__main__':
    main()
