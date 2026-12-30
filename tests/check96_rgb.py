"""Same GNU ARM flags, same I420, same guarded RGB565. No system or hardware timing."""
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import subprocess
from struct import pack
import av
import numpy as np
from unicorn import UC_HOOK_BLOCK
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_PC
from oasis_pages26_arm import compile_probe
from sps15 import packets
from verify_ce_vid1_matrix import decoder,planar_bytes

BASE='2c2b0e1e'
PATH='src/ce/ce_aa_rgb565.h'
ROOT=Path(__file__).resolve().parents[1]
SRC=0x100080
DST=0x200080
END=0x2f000
BODY="""
/* Match the public six-argument entry in ce_aa_video.c. */
__attribute__((noinline)) void probe(unsigned w,unsigned h,const unsigned char *y,
                                    const uint8_t *u,const uint8_t *v,uint16_t *out)
{
    i30_yuv420_to_rgb565_impl(w,h,y,u,v,out);
}
"""


def reference(raw,w,h):
    n=w*h
    a=np.frombuffer(raw,dtype=np.uint8).astype(np.int32)
    c=(a[:n].reshape(h,w)-16)*298+128
    d,e=(a[n:].reshape(2,h//2,w//2)-128).repeat(2,1).repeat(2,2)
    r,g,b=[np.clip(x>>8,0,255) for x in (c+409*e,c-100*d-208*e,c+516*d)]
    return ((r>>3)<<11 | (g>>2)<<5 | (b>>3)).astype('<u2').tobytes()


def compare():
    if not __debug__:raise ValueError('checks required')
    old=subprocess.check_output(['git','show',BASE+':'+PATH],cwd=ROOT).decode()
    new=(ROOT/PATH).read_text(encoding='utf8')
    assert old!=new
    ref=decoder()
    decoded=[planar_bytes(f) for p in packets(31,30,4) for f in ref.decode(av.Packet(p))]
    assert len(decoded)==4
    cases=[(800,480,buf) for buf in decoded]
    rng=Random(96)
    cases+=[(w,h,rng.randbytes(w*h*3//2)) for w,h in ((2,2),(6,4),(14,6),(320,240),(800,480))]
    cases.extend((16,16,bytes([v])*384) for v in (0,16,128,235,255))
    stats=[]
    pins=[]
    for version,header in (('baseline',old),('candidate',new)):
        cpu,entry=compile_probe(header+BODY,flags=('-std=c99',))
        for address in (SRC,DST):cpu.mem_map(address-128,0x100000)
        guard=bytes([0x5a])*128
        counts=[]
        digest=sha256()
        for w,h,raw in cases:
            assert len(raw)==w*h*3//2
            expect=reference(raw,w,h)
            cpu.mem_write(SRC-128,guard+raw+guard)
            cpu.mem_write(DST-128,guard+bytes([0xa5])*len(expect)+guard)
            u=SRC+w*h
            cpu.mem_write(0x2e000,pack('<II',u+w*h//4,DST))
            for i,x in enumerate((w,h,SRC,u)):cpu.reg_write(UC_ARM_REG_R0+i,x)
            cpu.reg_write(UC_ARM_REG_SP,0x2e000)
            cpu.reg_write(UC_ARM_REG_LR,END)
            count=0
            def block(c,pc,size,_):
                nonlocal count
                assert 0x10000<=pc<0x20000 and size>0 and not size%4
                count+=size//4
            if not counts:cpu.hook_add(UC_HOOK_BLOCK,block)
            cpu.emu_start(entry,END,count=50000000)
            assert cpu.reg_read(UC_ARM_REG_PC)==END
            assert cpu.mem_read(SRC-128,len(raw)+256)==guard+raw+guard
            assert cpu.mem_read(DST-128,len(expect)+256)==guard+expect+guard
            digest.update(expect)
            counts.append(count)
        pins.append(digest.hexdigest())
        stats.append(dict(version=version,source=sha256(header.encode()).hexdigest(),
                          block_instruction_slots=counts,decoded_total=sum(counts[:4])))
        print(version,counts[:4],flush=True)
    assert pins[0]==pins[1]
    return dict(physical=False,baseline=BASE,compiler='ARM GNU -Os Cortex-A8 A32 soft float',
                frames=[[w,h] for w,h,_ in cases],decoded=4,bytes=sum(w*h*2 for w,h,_ in cases),
                digest=pins[0],stats=stats)


if __name__=='__main__':
    print(json.dumps(compare(),indent=2,allow_nan=False))
