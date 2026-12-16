"""OASIS isolated Windows CE zlib + ARM reader. Host filesystem and CRT doubles."""
import json
import pefile
import struct
from hashlib import sha256
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR
from oasis_pages26_arm import compile_probe
from oasis27_delta import build, inspect, ENTRY, FINAL


def run(consumer=None, *, handles=False):
    stock,target,dll,table,data=parts=build()
    result=inspect(parts)
    if handles=='pair':
        code="""#include "oasis_delta_pair29.h"
        int probe(Pair29 *f, Request27 *q,Cas27 c){return pair29(f,q,c);}"""
    elif handles:
        code="""#include "oasis_delta_handle27.h"
        int probe(File27 *f, Request27 *q,Cas27 c){return file27(f,q,c);}"""
    else:
        code="""#include "oasis_delta27.h"
        int probe(Reader27 *r,Word a,Word b,Byte *d){return read27(r,a,b,d);}"""
    cpu,pc=compile_probe(code)
    image=pefile.PE(data=dll)
    base=image.OPTIONAL_HEADER.ImageBase
    cpu.mem_map(base,image.OPTIONAL_HEADER.SizeOfImage)
    cpu.mem_write(base,image.get_memory_mapped_image())
    exports={s.name:base+s.address for s in image.DIRECTORY_ENTRY_EXPORT.symbols}
    stub=0x30000
    ctx=0x40000
    idx=0x60000
    out=0x70000
    heap=0x90000
    cpu.mem_map(stub,0x90000)
    def word(v):
        return struct.pack('<I',v)
    for lib in image.DIRECTORY_ENTRY_IMPORT:
        for imp in lib.imports:
            cpu.mem_write(imp.address,word(stub+4*imp.ordinal))
    cpu.mem_write(idx,table)
    cpu.mem_write(ctx,struct.pack('<6I',idx,len(table)//20,len(data),stub,exports[b'uncompress'],exports[b'crc32']))
    live={}
    top=heap
    faults=set()
    maximum=0
    activity=dict(calls=0,source_bytes=0)
    def call(u,address,length,unused):
        nonlocal top,maximum
        arg,b,n,d=[u.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        ordinal=(address-stub)//4
        ret=arg
        if ordinal==0:
            activity["calls"]+=1
            activity["source_bytes"]+=n
            source=(stock,data)[arg]
            assert b+n<=len(source) and n<=33000
            part=source[b:b+n]
            if 'damage' in faults:
                part=bytes([part[0]^1])+part[1:]
            u.mem_write(d,part)
            ret=int('read' not in faults)
        elif ordinal==1041:
            if 'oom' in faults:
                ret=0
            else:
                ret=top
                live[top]=arg
                top+=(arg+15)&~15
                maximum=max(maximum,top-heap)
                assert top<=0xc0000
        elif ordinal==1018:
            if arg: del live[arg]
            if not live: top=heap
        elif ordinal==1044:
            assert n<=65536
            u.mem_write(arg,bytes(u.mem_read(b,n)))
        elif ordinal==1047:
            assert n<=65536
            u.mem_write(arg,bytes([b&255])*n)
        else:
            raise RuntimeError(ordinal)
        u.reg_write(UC_ARM_REG_R0,ret)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    cpu.hook_add(UC_HOOK_CODE,call,begin=stub,end=stub+0x4000)
    if handles:
        return consumer(cpu,pc,ctx,out,target,faults,activity)
    def read(start,n,ok=True):
        cpu.mem_write(out-4,b'edge')
        cpu.mem_write(out+min(n,65536),b'tail')
        for i,v in enumerate([ctx,start,n,out]):
            cpu.reg_write(UC_ARM_REG_R0+i,v)
        cpu.reg_write(UC_ARM_REG_SP,0x2fff0)
        cpu.reg_write(UC_ARM_REG_LR,0x2fff8)
        cpu.emu_start(pc,0x2fff8,count=40000000)
        assert not live and cpu.reg_read(UC_ARM_REG_PC)==0x2fff8
        assert cpu.reg_read(UC_ARM_REG_R0)==int(ok)
        assert cpu.mem_read(out-4,4)==b'edge' and cpu.mem_read(out+min(n,65536),4)==b'tail'
        if ok:
            block=bytes(cpu.mem_read(out,n))
            assert block==target[start:start+n]
            return block
    if consumer is not None:
        def invalidate():
            cpu.mem_write(ctx+24,word(0))
        return consumer(read,target,faults,activity,invalidate)
    first=next(a for a,b,c,k,h in ENTRY.iter_unpack(table) if not k)
    for error,start in [('read',0),('oom',0),('damage',0),('damage',first)]:
        faults.add(error)
        read(start,1,False)
        faults.clear()
    read(0,1)
    calls=activity["calls"]
    read(1,1)
    assert calls==activity["calls"]
    read(len(target),1,False)
    assert cpu.mem_read(ctx+24,4)==word(0)
    for start,n in [(len(target),1),(0xffffffff,2),(1,0xffffffff)]:
        read(start,n,False)
    for field,v in [(0,1),(4,0),(8,0xffffffff),(12,33001)]:
        cpu.mem_write(idx+field,word(v))
        read(0,1,False)
        cpu.mem_write(idx,table[:20])
    for start,n in [(len(target),0),(first-9,91),(32767,3),(len(target)-1,1)]:
        read(start,n)
    digest=sha256()
    for off in range(0,len(target),65536):
        digest.update(read(off,min(65536,len(target)-off)))
    assert digest.hexdigest()==FINAL
    print(json.dumps(dict(result,crc_and_uncompress='stock ARM',faults=11,
                          max_heap=maximum,arm_sha=digest.hexdigest()),indent=2))


if __name__=='__main__':
    run()
