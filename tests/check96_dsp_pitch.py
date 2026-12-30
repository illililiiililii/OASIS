"""Non-contiguous decoder planes. No hardware addresses, DMA or platform driver."""
from hashlib import sha256
from pathlib import Path
from struct import pack,unpack
import json
import av
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_PC
from check96_dsp import (SOURCE,STATE,MSG,END,OUTPUT,BYTES,SIZE,compile_probe,
                         uyvy,decoder,planar_bytes,packets)

CODE=SOURCE[:SOURCE.index('    return oasis_render96')]+"""
    OasisPlane96 y={m[16],m[17],m[18]},u={m[19],m[20],m[21]},v={m[22],m[23],m[24]};
    return oasis_render_planes96((OasisProducer *)m[0],y,u,v,m[3],m[4],m[5]);
}
"""
# Y, U, V in deliberately non-monotonic order with asymmetric row padding.
BASES=(0x100080,0x500080,0x300080)
WIDTHS=(800,400,400)
HEIGHTS=(480,240,240)


def run():
    if not __debug__:
        raise ValueError('producer checks required')
    cpu,entry=compile_probe(CODE,flags=('-std=c99',))
    cpu.mem_map(MSG,4096)
    for base in BASES+(OUTPUT,):
        cpu.mem_map(base-128,0x100000)
    def invoke(desc):
        cpu.mem_write(MSG,pack('<6I',STATE,0,0,OUTPUT,BYTES,0x12345678))
        cpu.mem_write(MSG+64,pack('<9I',*desc))
        cpu.reg_write(UC_ARM_REG_SP,0x2e000)
        cpu.reg_write(UC_ARM_REG_LR,END)
        cpu.emu_start(entry,END,count=30_000_000)
        assert cpu.reg_read(UC_ARM_REG_PC)==END
        return cpu.reg_read(UC_ARM_REG_R0)
    def word(addr):
        return unpack('<I',cpu.mem_read(addr,4))[0]
    def descriptor(pitches):
        return [k for b,w,h,p in zip(BASES,WIDTHS,HEIGHTS,pitches,strict=True)
                for k in (b,(h-1)*p+w,p)]
    guard=b'\xad'*128
    blank=b'\x55'*BYTES
    cpu.mem_write(OUTPUT-128,guard+blank+guard)
    desc=descriptor((896,448,416))
    invalid=[]
    for i,w in enumerate(WIDTHS):
        for field,values in enumerate(((0,BASES[i]+1,STATE,OUTPUT,BASES[(i+1)%3],0xffffff80),
                                       (0,desc[i*3+1]-1,0xffffffff),
                                       (0,w-4,w+2,0xfffffffc))):
            for value in values:
                bad=desc.copy()
                bad[i*3+field]=value
                invalid.append(bad)
    for bad in invalid:
        assert not invoke(bad) and not word(STATE) and not word(MSG+512)
    assert cpu.mem_read(OUTPUT-128,BYTES+256)==guard+blank+guard
    callback=word(MSG+48)
    assert 0x10000<=callback<END
    def check(c,pc,size,_):
        assert word(STATE)==1 and pc==callback
        assert c.mem_read(OUTPUT-128,BYTES+256)==guard+expected+guard
        calls.append(pc)
    cpu.hook_add(UC_HOOK_CODE,check,begin=callback,end=callback)
    ref=decoder()
    frames=[planar_bytes(f) for p in packets(31,30,4) for f in ref.decode(av.Packet(p))]
    assert len(frames)==4
    digest=sha256()
    for pitches,raw in zip(((800,400,400),(896,448,416),(1024,512,512),(804,404,408)),frames,strict=True):
        expected=uyvy(raw)
        digest.update(expected)
        desc=descriptor(pitches)
        original=[]
        offset=0
        for i,(b,w,h,p) in enumerate(zip(BASES,WIDTHS,HEIGHTS,pitches,strict=True)):
            buf=bytearray([0xc1+i])*desc[3*i+1]
            for j in range(h):
                buf[j*p:j*p+w]=raw[offset:offset+w]
                offset+=w
            original.append(guard+bytes(buf)+guard)
            cpu.mem_write(b-128,original[-1])
        assert offset==SIZE
        cpu.mem_write(OUTPUT-128,guard+blank+guard)
        cpu.mem_write(MSG+512,bytes(40))
        calls=[]
        assert invoke(desc)==1 and len(calls)==word(MSG+512)==3 and not word(STATE)
        for i,(base,data) in enumerate(zip(BASES,original,strict=True)):
            assert cpu.mem_read(base-128,len(data))==data
            assert unpack('<3I',cpu.mem_read(MSG+516+12*i,12))==(OUTPUT+256000*i,256000,1)
        assert cpu.mem_read(OUTPUT-128,BYTES+256)==guard+expected+guard
    return dict(physical=False,compiler='ARM GNU, reference intrinsic semantics',
                source=sha256((Path(__file__).resolve().parents[1]/'src/dsp/oasis_i420_band.h').read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
                frames=len(frames),compared_bytes=len(frames)*BYTES,invalid=len(invalid),
                output=digest.hexdigest(),cache_calls_per_frame=3)


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
