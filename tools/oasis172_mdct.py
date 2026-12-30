"""Generate fixed AAC rotation coefficients from a known ARM scalar run, never from audio."""
from hashlib import sha256
from struct import unpack_from
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1
from oasis50_fixed import Fixed

SEED='6626762dac19495cb9bdba94247ad0e4bc51b92ae3e736a03756651d63df9110'
SOURCE='b5ae3f0a11bd4a438a95e7ffb01bee51a9a0110dbcc250b87d42798490ebc5a1'
COEFFICIENTS='d2bf156ede48d0c2ecb05bcb79f7c1717f685652c339eb0fb737c239dfea3790'


def rotations(f):
    """Check the full unpermuted table and its key on every new start."""
    calls=[]
    def record(cpu,pc,size,_):
        s=cpu.reg_read(UC_ARM_REG_R0)
        data=cpu.mem_read(s,96)
        n,inv=unpack_from('<ii',data)
        scale=unpack_from('<d',data,88)[0]
        calls.append((n,inv,scale,s,cpu.reg_read(UC_ARM_REG_R1)!=0))
    entry=f.sym['ff_tx_mdct_gen_exp_int32']
    handle=f.cpu.hook_add(UC_HOOK_CODE,record,begin=entry,end=entry)
    try:
        if f.start(b'\x11\x90')!=0:
            raise ValueError('decoder startup failed')
    finally:
        f.cpu.hook_del(handle)
    if [c[0] for c in calls]!=[64,64,96,120,128,480,512,768,960,1024,1024]:
        raise ValueError('unexpected transform set')
    result={}
    for n,inv,scale,s,pre in calls:
        ptr=unpack_from('<I',f.cpu.mem_read(s+12,4))[0]
        key=(n,inv,scale)
        if key in result or pre!=bool(inv) or not 0x1000000<=ptr<=0x1400000-4*n*(1+pre):
            raise ValueError('unexpected ARM AVTX layout')
        result[key]=bytes(f.cpu.mem_read(ptr+4*n*pre,4*n))
    if sha256(b''.join(result.values())).hexdigest()!=COEFFICIENTS or f.stop()!=0:
        raise ValueError('changed transform factors or heap not released')
    return result


def generate(template,seed):
    if not __debug__ or sha256(seed.read_bytes()).hexdigest()!=SEED or sha256(template.read_bytes()).hexdigest()!=SOURCE:
        raise ValueError('pinned scalar seed and private template required')
    tables=rotations(Fixed(seed))
    body=template.read_text()
    pos=body.index('    for (int i = 0; i < len4; i++) {',body.index('int TX_TAB(ff_tx_mdct_gen_exp)('))
    lines=['    /* Fixed ARM rotations only. Keep allocation, permutation and unknown scales intact. */',
           '    const TXComplex *fixed172 = NULL;']
    for (n,inv,scale),raw in tables.items():
        lines.append(f'    if (s->len == {n} && s->inv == {inv} && s->scale_d == {scale.hex()}) {{')
        lines.append(f'        static const TXComplex table[{n//2}] = {{')
        for off in range(0,len(raw),8):
            lines.append('            {%d,%d},'%unpack_from('<ii',raw,off))
        lines.extend(['        };','        fixed172 = table;','    }'])
    lines.extend(['    if (fixed172)', '        memcpy(s->exp + off, fixed172, len4 * sizeof(*s->exp));',
                  '    else'])
    return (body[:pos]+'\n'.join(lines)+'\n'+body[pos:]).splitlines()
