"""Compare R12 scalar CE stereo mixing with a complete-block specialization."""
import json
import sys
from hashlib import sha256
from random import Random
from struct import pack, unpack
from unicorn import UC_HOOK_BLOCK
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC
from oasis_pages26_arm import compile_probe
import oasis_a011_receiver as kit

Q,OUT,N,END=0x100080,0x103081,3840,0x2f000
GUARD=b'\x7b'*64
BODY="""
_Static_assert(sizeof(I30PcmQueue)==7712,"ARM layout");
const uint8_t *probe(I30PcmQueue *q,uint8_t *out,unsigned mask,unsigned mode) {
    const uint8_t *view=0;
    uint64_t ticket;
    int result=i30_pcm_prepare_view(q,out,I30_MIX_BLOCK_BYTES,&ticket,mask,&view);
    if (result!=1) return result ? (const uint8_t *)1 : 0;
    if (ticket!=72 || !q->active || q->generation!=ticket) return (const uint8_t *)2;
    if (mode==2U && i30_pcm_stop(q,2)!=0) return (const uint8_t *)3;
    if (i30_pcm_finish(q,ticket,mode!=0U)!=(mode==2U ? -1 : 0)) return (const uint8_t *)4;
    if (i30_pcm_finish(q,ticket,1)!=-1) return (const uint8_t *)5;
    return view;
}
"""


def oracle(raw,media,guide,mask,duck):
    a,b=media==N,guide==N or (mask and guide)
    if not a and not b:return None
    output=[]
    samples=unpack('<3840h',raw)
    for i in range(N//2):
        m=samples[i] if a else 0
        if b and i*2<guide:
            if duck:m=(abs(m)//4)*(-1 if m<0 else 1)
            m+=samples[N//2+i]
        output.append(max(-32768,min(32767,m)))
    return pack('<1920h',*output)


def cases():
    rng=Random(9112)
    raw=rng.randbytes(N*2)
    for name,a,b,mask,duck in [('full',N,N,0,1),('sum',N,N,0,0),('media',N,0,0,1),
        ('guide',0,N,0,1),('partial',N-4,N,0,1),('tail',N,N-4,2,1),
        ('no_tail',N,N-4,0,1),('waiting',N-4,4,0,1)]:
        yield name,raw,a,b,mask,duck
    # Every signed music value, both clip limits and opposite-channel inputs.
    values=(-32768,32767,-32767,32766,0,1,-1,8192,-8192)
    for j in range(0,65536,1920):
        music=[((j+i)&65535)-32768 for i in range(1920)]
        guide=[values[(j+i)%len(values)] for i in range(1920)]
        yield 'range',pack('<3840h',*music,*guide),N,N,0,1


def run_one(header):
    cpu,entry=compile_probe(header.decode()+BODY,flags=('-std=c11','-Wno-unused-function'))
    cpu.mem_map(0x100000,0x5000)
    def count(c,pc,size,_):
        nonlocal slots
        assert 0x10000<=pc<0x20000 and size and size%4==0
        slots+=size//4
    cpu.hook_add(UC_HOOK_BLOCK,count)
    totals={}
    digest=sha256()
    observed=0
    for name,raw,a,b,mask,duck in cases():
        expected=oracle(raw,a,b,mask,duck)
        for mode in ((1,) if name=='range' else (0,1,2)):
            slots=0
            def state(x,y,generation):
                return raw+pack('<IIQIII4x',x,y,generation,0,0,duck)
            initial=state(a,b,71)
            untouched=b'\x95'*N
            cpu.mem_write(Q-64,GUARD+initial+GUARD)
            cpu.mem_write(OUT-64,GUARD+untouched+GUARD)
            for i,value in enumerate((Q,OUT,mask,mode)):cpu.reg_write(UC_ARM_REG_R0+i,value)
            cpu.reg_write(UC_ARM_REG_SP,0x2e000)
            cpu.reg_write(UC_ARM_REG_LR,END)
            cpu.emu_start(entry,END,count=500000)
            assert cpu.reg_read(UC_ARM_REG_PC)==END
            value=cpu.reg_read(UC_ARM_REG_R0)
            dst=untouched
            final=initial
            if expected is None:assert value==0
            else:
                m=a==N
                g=b==N or bool(mask and b)
                pointer=Q if m and not g else Q+N if b==N and not m else OUT
                assert value==pointer and cpu.mem_read(value,N)==expected,(name,mode)
                if pointer==OUT:dst=expected
                final=state(0 if m and mode==1 else a,0 if mode==2 or (g and mode==1) else b,72)
                digest.update(expected)
            assert cpu.mem_read(Q-64,len(final)+128)==GUARD+final+GUARD
            assert cpu.mem_read(OUT-64,N+128)==GUARD+dst+GUARD
            observed+=1
            if mode==1:totals[name]=max(slots,totals.get(name,0))
    return dict(cases=observed,pcm=digest.hexdigest(),issued_block_slots=totals)


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed local queue')
    root=kit.ROOT/'src/ce'
    queue,body=[(root/p).read_bytes() for p in (kit.QUEUE,kit.FULL_MIX)]
    before,after=map(run_one,(queue,kit.complete_blocks(queue,body)))
    assert before['pcm']==after['pcm'] and before['cases']==after['cases']==59
    for key in ('full','range'):
        assert after['issued_block_slots'][key]<before['issued_block_slots'][key]
    return dict(physical=False,installed=False,release=False,scope='ARM scalar prepare/finish only',
                flags='cortex-a8 ARM -Os soft',before=before,after=after)


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
