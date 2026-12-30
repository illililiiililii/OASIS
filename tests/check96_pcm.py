"""Measure only the synchronous PCM prepare step. No API calls to a device."""
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from struct import pack
from subprocess import check_output

from unicorn import UC_HOOK_BLOCK
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_PC
from oasis_pages26_arm import compile_probe

ROOT=Path(__file__).resolve().parents[1]
PATH='src/ce/experiments/ce_pcm_queue.h'
BASE='fdffa2bf'
END=0x2f000
Q=0x100080
OUT=Q+0x3000
N=3840
BODY="""
_Static_assert(sizeof(I30PcmQueue)==7712,"ARM layout");
const uint8_t *probe(I30PcmQueue *q,uint8_t *out,unsigned partial) {
    const uint8_t *view=0;
    uint64_t ticket;
    return i30_pcm_prepare_view(q,out,I30_MIX_BLOCK_BYTES,&ticket,partial,&view)==1 &&
           ticket==72 && q->active ? view : 0;
}
"""


def run():
    if not __debug__:
        raise ValueError('enable verification')
    old=check_output(['git','show',BASE+':'+PATH],cwd=ROOT).decode()
    new=(ROOT/PATH).read_text(encoding='utf8')
    assert new!=old
    rng=Random(96)
    raw=rng.randbytes(2*N)
    guard=b'\x5c'*128
    cases=[('guide',0,N,0),('waiting_music',N-4,N,0),('music',N,0,0),
           ('mixed',N,N,0),('tail',0,4,2),('mixed_tail',N,N-4,2)]
    results=[]
    for version,header in (('baseline',old),('candidate',new)):
        cpu,entry=compile_probe(header+BODY,flags=('-std=c11','-Wno-unused-function'))
        cpu.mem_map(Q-128,0x5000)
        def block(c,pc,size,_):
            nonlocal count
            assert 0x10000<=pc<0x20000 and size and size%4==0
            count+=size//4
        cpu.hook_add(UC_HOOK_BLOCK,block)
        rows={}
        for case,media,guide,mask in cases:
            count=0
            sample=raw+pack('<IIQIII4x',media,guide,71,0,0,1)
            cpu.mem_write(Q-128,guard+sample+guard)
            cpu.mem_write(OUT-128,guard+bytes([0xa5])*N+guard)
            for i,x in enumerate((Q,OUT,mask)):cpu.reg_write(UC_ARM_REG_R0+i,x)
            cpu.reg_write(UC_ARM_REG_SP,0x2e000)
            cpu.reg_write(UC_ARM_REG_LR,END)
            cpu.emu_start(entry,END,count=500000)
            assert cpu.reg_read(UC_ARM_REG_PC)==END
            view=cpu.reg_read(UC_ARM_REG_R0)
            flags=int(media==N)+2*int(guide==N or bool(guide and mask))
            after=raw+pack('<IIQIII4x',media,guide,72,1,flags,1)
            assert cpu.mem_read(Q-128,len(sample)+256)==guard+after+guard
            direct=version=='candidate' and flags==2 and guide==N
            assert view==(Q if flags==1 else Q+N if direct else OUT)
            pcm=cpu.mem_read(view,N)
            if flags==2:assert pcm==raw[N:N+guide]+bytes(N-guide)
            if flags==1:assert pcm==raw[:N]
            assert cpu.mem_read(OUT-128,N+256)==guard+(pcm if view==OUT else bytes([0xa5])*N)+guard
            rows[case]=dict(slots=count,output_bytes_written=N if view==OUT else 0,
                            sha256=sha256(pcm).hexdigest())
        results.append(dict(version=version,rows=rows))
    a,b=[r['rows'] for r in results]
    assert all(a[k]['sha256']==b[k]['sha256'] for k in a)
    assert b['guide']['slots']<a['guide']['slots']
    return dict(physical=False,base=BASE,prepare_only=results)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
