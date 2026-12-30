"""Private ARM AV89 consumer. No CE process, disk overlay, rendering or installation."""
from collections import Counter
from hashlib import sha256
import json
from struct import pack
from pathlib import Path
import zlib
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_PC

from check89_artsize import make,DOC
from oasis89_atlas import IMAGE,HEADER,MAX,BLOCK,ABS,KEEP,DELTA,PROTECTED
from oasis_pages26_arm import compile_probe

CODE="""#define OASIS_ATLAS98_MODEL
#include "atlas98.h"
int probe(void)
{
    const uint32_t *m=(const uint32_t *)0x40000;
    return av98_picture((const uint8_t *)m[0],m[1],m[2],m[3],(const uint32_t *)m[4],
                         m[5],(uint32_t *)m[6],m[7],(const volatile uint32_t *)m[8],m[9],
                         (Atlas98Crc)m[10],(Atlas98Decode)m[11]);
}
"""
MSG,CRC,INFLATE,GEN,END=0x40000,0x41000,0x41004,0x40300,0x2fff8
PACK,SRC,DST=0x100000,0x401000,0x501000
GUARD=b'\x8c'*128
PIN='b46636ff6fb275b4a2404f948124ef06738aa73938fb21258b340fb9170cb7e0'


class Trial:
    def __init__(self,code=CODE):
        cpu,self.pc=compile_probe(code,flags=('-std=c99',))
        self.cpu=cpu
        cpu.mem_map(MSG,8192)
        cpu.mem_map(PACK,0x300000)
        for addr in (SRC,DST):
            cpu.mem_map(addr-4096,0xc0000)
        cpu.mem_write(CRC,pack('<II',0xe12fff1e,0xe12fff1e))
        cpu.hook_add(UC_HOOK_CODE,self.service,begin=CRC,end=INFLATE)

    def service(self,cpu,addr,size,unused):
        a,n,p,k=(cpu.reg_read(UC_ARM_REG_R0+i) for i in range(4))
        if addr==CRC:
            assert 0<p<=MAX and any(base<=n<=base+self.n-p for base in (SRC,DST))
            result=zlib.crc32(cpu.mem_read(n,p),a)
            self.checks+=1
        else:
            assert addr==INFLATE and PACK+self.start<=a<=PACK+self.size-n and 0<n<=MAX
            assert 0<k<=MAX and DST<=p<=DST+self.n-k
            packed=cpu.mem_read(a,n)
            z=zlib.decompressobj()
            data=z.decompress(packed,k+1)
            assert len(data)==k and z.eof and not z.unused_data and not z.unconsumed_tail
            self.calls+=1
            if self.fault==('damage',self.calls):
                data=data[:-1]+bytes([data[-1]^1])
            cpu.mem_write(p,data)
            result=int(self.fault!=('fail',self.calls))
        if self.fault==('crc',self.checks) or self.fault==('decode',self.calls):
            cpu.mem_write(GEN,pack('<I',87))
        cpu.reg_write(UC_ARM_REG_R0,result)

    def call(self,ident,offset,source,*,fault=None,alter=None):
        cpu=self.cpu
        self.fault=fault
        self.checks=self.calls=0
        self.n=len(source)
        args=[PACK,self.size,ident,offset,SRC,self.n,DST,self.n,GEN,86,CRC,INFLATE]
        if alter is not None:
            j,value=alter
            args[j]=value
        cpu.mem_write(MSG,pack('<12I',*args))
        cpu.mem_write(GEN,pack('<I',86))
        cpu.mem_write(SRC-128,GUARD+source+GUARD)
        cpu.mem_write(DST-128,GUARD+b'\xcc'*self.n+GUARD)
        cpu.reg_write(UC_ARM_REG_SP,0x2eff0)
        cpu.reg_write(UC_ARM_REG_LR,END)
        cpu.emu_start(self.pc,END,count=6_000_000)
        assert cpu.reg_read(UC_ARM_REG_PC)==END
        assert cpu.mem_read(SRC-128,self.n+256)==GUARD+source+GUARD
        assert cpu.mem_read(DST-128,128)==GUARD and cpu.mem_read(DST+self.n,128)==GUARD
        accepted=cpu.reg_read(UC_ARM_REG_R0)
        assert accepted in (0,1)
        return bytes(cpu.mem_read(DST,self.n)) if accepted else None


def audit():
    if not __debug__:
        raise ValueError('verification required')
    trial=Trial()
    before,after,atlas=make()
    ref=json.loads((DOC/'oasis89/atlas89.json').read_bytes())['delta']
    assert sha256(atlas.data).hexdigest()==ref['pack_sha']==PIN
    assert sha256(before).hexdigest()==ref['input'] and sha256(after).hexdigest()==ref['output']
    trial.start,trial.size=atlas.start,len(atlas.data)
    trial.cpu.mem_write(PACK,atlas.data)
    methods=Counter()
    rebuilt=bytearray(before)
    multi=None
    calls=0
    for pos,(ident,(a,n,_,_,row)) in enumerate(atlas.pictures.items()):
        ops=[]
        for j in range((n+MAX-1)//MAX):
            _,_,op=BLOCK.unpack_from(atlas.data,atlas.index+BLOCK.size*(row+j))
            methods[op]+=min(MAX,n-j*MAX)
            ops.append(op)
        source=before[a:a+n]
        output=trial.call(ident,a,source)
        assert output==after[a:a+n] and trial.calls==sum(k!=KEEP for k in ops)
        assert trial.checks==2*len(ops)
        rebuilt[a:a+n]=output
        calls+=trial.calls
        if multi is None and trial.calls>=3 and ops[0]!=KEEP:
            multi=(ident,a,source,pos,row,trial.calls,len(ops))
    assert rebuilt==after and calls==ref['kinds']['direct']+ref['kinds']['xor']
    assert sum(methods.values())==ref['pixels']*2
    ident,a,src,pos,row,streams,blocks=multi
    invalid=[(0,0),(0,PACK+1),(1,trial.size-1),(2,675),(3,a+4),(4,0),(4,SRC+1),
             (4,PACK),(4,0xfffffffc),(5,len(src)-4),(6,SRC+4),(6,PACK),(6,0xfffffffc),
             (7,len(src)-1),(8,0),(8,GEN+2),(8,SRC),(8,DST),(8,PACK),(9,0),(9,87),(10,0),(11,0)]
    invalid.extend((2,i) for i in sorted(PROTECTED))
    for change in invalid:
        assert trial.call(ident,a,src,alter=change) is None and trial.calls==0
    assert trial.call(ident,a,src[:-1]+bytes([src[-1]^1])) is None and trial.calls==0
    faults=[('crc',1),('crc',blocks),('crc',blocks*2),('decode',1),('decode',streams),
            ('damage',streams),('fail',streams)]
    for fault in faults:
        assert trial.call(ident,a,src,fault=fault) is None
        if fault[0]=='decode':
            assert trial.calls==fault[1]
    index=atlas.index+row*BLOCK.size
    descriptor=HEADER.size+pos*IMAGE.size
    changes=[(0,0),(descriptor+20,0xffffffff),(index,0xffffffff),(index+4,3<<16),
             (index+4,0),(index+4,(2<<16)|1)]
    for at,value in changes:
        trial.cpu.mem_write(PACK+at,pack('<I',value))
        assert trial.call(ident,a,src) is None and trial.calls==0
        trial.cpu.mem_write(PACK+at,atlas.data[at:at+4])
    assert trial.cpu.mem_read(PACK,len(atlas.data))==atlas.data
    assert trial.call(ident,a,src)==after[a:a+len(src)]
    return dict(physical=False,virtual_ce=False,arm=True,zlib='host model',pack=PIN,
                images=len(atlas.pictures),pixels_bytes=sum(methods.values()),unpacks=calls,
                direct_bytes=methods[ABS],xor_bytes=methods[DELTA],copy_bytes=methods[KEEP],
                original_copy_avoided=methods[ABS]+methods[DELTA],output=sha256(rebuilt).hexdigest(),
                rejected=len(invalid)+1+len(changes)+len(faults),late_blocks=blocks,
                late_streams=streams,recovered=True,source=sha256((Path(__file__).resolve().parents[1]/
                    'src/ce/experiments/atlas98.h').read_bytes().replace(b'\r\n',b'\n')).hexdigest())


if __name__=='__main__':
    print(json.dumps(audit(),indent=2))
