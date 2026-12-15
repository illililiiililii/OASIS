"""OASIS .061 ARM loader in private Unicorn RAM. No C64x+ or MMIO model."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC

BASE, TABLE, ARM, IVA, DDR = 0x10000000, 0x254410, 0x30000000, 0x40000000, 0x83c00000
STOP=0x20000000
SPAN=4<<20

def probe(path):
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'
    with pefile.PE(data=raw) as pe:
        assert pe.OPTIONAL_HEADER.ImageBase==BASE
        image=pe.get_memory_mapped_image()
    assert struct.unpack_from('<3I',image,0x256524)==(BASE+0x25a2f8,BASE+0x25a2fc,BASE+0x25a2f0)
    records=list(struct.iter_unpack('<III',image[TABLE:TABLE+51*12]))
    assert records.pop()==(0,0,0)
    expected=bytearray(SPAN)
    transfers=[]
    for dest,n,src in records:
        pos=dest-DDR
        assert 0<=pos<pos+n<=SPAN and BASE<=src<src+n<=BASE+len(image)
        assert pos+n<=0x800 or pos>=0x808
        expected[pos:pos+n]=image[src-BASE:src-BASE+n]
        transfers.append((ARM+pos,src,n))
    assert sum(n for _,n,_ in records)==2437588
    u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    for addr,size in ((BASE,0x300000),(ARM,SPAN),(IVA,1<<24),(STOP,0x10000)):
        u.mem_map(addr,size)
    u.mem_write(BASE,bytes(image))
    def put(rva,value):
        u.mem_write(BASE+rva,struct.pack('<I',value))
    for addr,val in [(0x25a180,IVA),(0x25a2f8,ARM),(0x25a2fc,DDR),(0x25a2f0,SPAN)]:
        put(addr,val)
    fills=[]
    copies=[]
    def library(cpu,pc,size,user):
        dst,src,n=[cpu.reg_read(UC_ARM_REG_R0+i) for i in range(3)]
        if pc==BASE+0x258fa4:
            fills.append((dst,src,n))
            assert (dst,src,n) in [(IVA+0x7f8000,1,32768),(IVA+0xf04000,0,49152),(ARM,0,SPAN)]
            cpu.mem_write(dst,bytes([src])*n)
        else:
            assert pc==BASE+0x258f84 and (dst,src,n)==transfers[len(copies)]
            copies.append((dst,src,n))
            cpu.mem_write(dst,bytes(cpu.mem_read(src,n)))
        cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))
    u.hook_add(UC_HOOK_CODE,library,begin=BASE+0x258f84,end=BASE+0x258fa4)
    for iteration in range(2):
        u.mem_write(ARM+0x800,struct.pack('<II',0xabcd5678,0x5a5a7c7c))
        u.reg_write(UC_ARM_REG_R0,BASE+TABLE)
        u.reg_write(UC_ARM_REG_SP,STOP+0xf000)
        u.reg_write(UC_ARM_REG_LR,STOP)
        u.emu_start(BASE+0x257530,STOP,count=20000)
        assert u.reg_read(UC_ARM_REG_PC)==STOP and u.reg_read(UC_ARM_REG_R0)==1
        assert len(fills)==3 and fills[-1]==(ARM,0,SPAN) and copies==transfers
        assert u.mem_read(ARM,SPAN)==expected and u.mem_read(ARM+0x800,8)==bytes(8)
        fills.clear()
        copies.clear()
    return dict(arm_loader_runs=2,segments=len(transfers),bytes_per_load=sum(n for _,_,n in transfers),
                pre_start_ddr_sha256=hashlib.sha256(expected).hexdigest(),dsp_executed=False)

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    print(json.dumps(probe(Path(sys.argv[1]))))
