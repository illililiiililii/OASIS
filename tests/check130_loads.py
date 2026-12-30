"""Cortex-A8 isolated merge cost, not complete decode timing."""
import json
from collections import Counter
from random import Random
from struct import unpack_from
from unicorn import UC_HOOK_CODE,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE,UC_MEM_READ
from unicorn.arm_const import UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1

from check101_arm import direct
from oasis_pages26_arm import compile_probe

SRC="""
#include <stdint.h>
#define OASIS_ATLAS98_MODEL 1
#include "atlas130.h"
void probe(unsigned words,unsigned original)
{
    uint32_t *out=(uint32_t *)0x50080;
    const uint32_t *delta=(const uint32_t *)0x60080;
    const uint32_t *source=(const uint32_t *)0x70080;
#ifdef FUSED
    av130_merge(out,delta,source,words,original);
#else
    for (uint32_t i=0;i<words;i++) out[i]^=delta[i];
    if (original) for (uint32_t i=0;i<words;i++) out[i]^=source[i];
#endif
}
"""


def counts(pack):
    sizes=Counter()
    seen=set()
    for i in range(646):
        _,_,n,_,_,first=unpack_from('<6I',pack,16+24*i)
        for offset in range(0,n,32768):
            r=first+offset//32768
            assert r not in seen
            seen.add(r)
            op=unpack_from('<I',pack,16+646*24+8*r+4)[0]>>16
            if op>=3:sizes[min(n-offset,32768),(op-3)&1]+=1
    assert seen==set(range(2618)) and sum(sizes.values())==391
    return sizes


def measure(sizes,fused):
    flags=('-std=c99','-DFUSED') if fused else ('-std=c99',)
    cpu,pc=compile_probe(SRC,flags=flags)
    cpu.mem_map(0x50000,0x30000)
    def ins(c,addr,width,context):
        assert width==4
        row['instructions']+=1
    def mem(c,kind,addr,width,value,context):
        base=addr&0xf0000
        assert base in ptrs and base+128<=addr and addr+width<=base+128+n
        if kind!=UC_MEM_READ:assert base==ptrs[0]
        row['read' if kind==UC_MEM_READ else 'written']+=width
    cpu.hook_add(UC_HOOK_CODE,ins)
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,mem,begin=0x50000,end=0x7ffff)
    ptrs=(0x50000,0x60000,0x70000)
    guard=bytes([171])*128
    rng=Random(130)
    out={}
    for (n,mode),times in sorted(sizes.items()):
        assert n%4==0 and 0<n<=32768
        row=Counter()
        data=[rng.randbytes(n) for _ in ptrs]
        for addr,payload in zip(ptrs,data,strict=True):cpu.mem_write(addr,guard+payload+guard)
        for reg,val in ((UC_ARM_REG_SP,0x2e000),(UC_ARM_REG_LR,0x2f000),
                        (UC_ARM_REG_R0,n//4),(UC_ARM_REG_R1,mode)):
            cpu.reg_write(reg,val)
        cpu.emu_start(pc,0x2f000,count=300000)
        assert cpu.reg_read(UC_ARM_REG_PC)==0x2f000
        expected=bytes(a^b^(c if mode else 0) for a,b,c in zip(*data,strict=True))
        assert cpu.mem_read(ptrs[0],n+256)==guard+expected+guard
        assert row['read']==n*(2+mode*(1 if fused else 2))
        assert row['written']==n*(1+(mode if not fused else 0))
        out[n,mode]=row
    return out


def run():
    if not __debug__:raise ValueError('require full output checks')
    sizes=counts(direct()[2])
    old,new=measure(sizes,False),measure(sizes,True)
    def total(values):
        return {k:sum(row[k]*sizes[key] for key,row in values.items())
                for k in ('instructions','read','written')}
    return dict(physical=False,scope='linked merge kernel only, weighted by direct AV101 rows',
                lengths=len(sizes),rows=sum(sizes.values()),before=total(old),after=total(new))


if __name__=='__main__':print(json.dumps(run(),indent=2))
