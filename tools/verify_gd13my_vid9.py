"""Follow .061 videodev query replies into the ARM 14 MiB reservation manager.

No physical memory mapping. The input sizes below are synthetic, not DSP output.
"""
from hashlib import sha256
from pathlib import Path
import argparse
from struct import pack, unpack
import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR

LOW, HIGH = 0x82800000, 0x83600000
OBJ, REQUEST, STOP = 0x20000000, 0x20001000, 0x20002000


def verify(root, dis):
    data = (root/'videodev.dll').read_bytes()
    assert sha256(data).hexdigest()=='8ea6bc31284d8225680ff0dad537e037df2126f7bdf05de490739c7771787ebf'
    code = pefile.PE(data=data).get_memory_mapped_image()
    cpu = Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(0x10000000,(len(code)+4095)&~4095)
    cpu.mem_write(0x10000000,code)
    cpu.mem_map(OBJ,0x10000)
    reg = lambda n: cpu.reg_read(UC_ARM_REG_R0+n)
    word = lambda p: unpack('<I',cpu.mem_read(p,4))[0]
    allocated = set()
    seen = []

    next_meta = 0

    def intercept(c,pc,size,_):
        nonlocal next_meta
        if pc==0x1000e628:
            assert reg(0)==0x2c
            addr = OBJ+0x3000+next_meta*64
            next_meta += 1
            assert addr not in allocated and addr<OBJ+0xb000
            allocated.add(addr)
            c.reg_write(UC_ARM_REG_R0,addr)
        elif pc==0x1000e638:
            allocated.remove(reg(0))
        elif pc==0x1000e648:
            assert reg(1)==OBJ+0x84 and reg(2)==0xd4
            c.mem_write(reg(0),bytes(c.mem_read(reg(1),reg(2))))
        elif pc==0x10008870:
            seen.append((reg(3),reg(1)))
            return
        elif pc!=0x1000e084:
            return
        c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))

    cpu.hook_add(UC_HOOK_CODE,intercept)

    def run(rva,*args):
        for i,arg in enumerate(args):
            cpu.reg_write(UC_ARM_REG_R0+i,arg)
        cpu.reg_write(UC_ARM_REG_SP,OBJ+0xf000)
        cpu.reg_write(UC_ARM_REG_LR,STOP)
        cpu.emu_start(0x10000000+rva,STOP,count=10000)
        assert cpu.reg_read(UC_ARM_REG_PC)==STOP and cpu.reg_read(UC_ARM_REG_SP)==OBJ+0xf000
        return reg(0)

    def nodes():
        p = word(OBJ+0x6f4)
        output, prev, cursor = [],0,LOW
        while p:
            assert p in allocated and word(p)==prev and word(p+20)==cursor
            size = word(p+28)
            cursor += size
            assert 0<size and cursor<=HIGH
            if word(p+8):
                alignment, address, request = word(p+16),word(p+24),word(p+32)
                assert address%alignment==0 and word(p+20)<=address and address+request==cursor
            output.append((word(p+8),size))
            prev,p = p,word(p+4)
        assert cursor==HIGH and len(output)==len(allocated)
        return output

    def start():
        nonlocal next_meta
        next_meta = 0
        assert not allocated
        cpu.mem_write(OBJ,bytes(0x2000))
        cpu.mem_write(REQUEST,pack('<8I',6,0,800,480,0,800,480,1600))
        cpu.mem_write(REQUEST+0x74,pack('<I',3))
        run(0x8e78,OBJ,LOW,HIGH)
        assert nodes()==[(0,HIGH-LOW)]
        run(0x858c,OBJ,REQUEST,1)
        assert word(OBJ+0x44)==5

    def stop():
        run(0x8e40,OBJ)
        assert not allocated and not word(OBJ+0x6f4)

    def reply(descriptors,status=0,rows=None):
        assert len(descriptors)<=10
        cpu.mem_write(OBJ+0x78,bytes(0xe0))
        cpu.mem_write(OBJ+0x88,pack('<II',len(descriptors),status))
        for i,(size,align) in enumerate(descriptors):
            cpu.mem_write(OBJ+0x94+20*i,pack('<II',size,align))
        if rows is not None:
            assert descriptors==[(r[1],r[2]) for r in rows]
            for i,row in enumerate(rows):
                cpu.mem_write(OBJ+0x90+20*i,pack('<5I',*row))
        seen.clear()
        rc = run(0x94a4,OBJ,REQUEST,1)
        assert seen==([] if status else descriptors)
        if not rc:
            for i,(size,align) in enumerate(descriptors):
                size2,align2,addr = unpack('<III',cpu.mem_read(OBJ+0x190+20*i,12))
                assert (size2,align2)==(size,align) and LOW<=addr<HIGH
        print(hex(rc),nodes())
        return rc

    failure = 0x80004005
    for d,s,expected in [([],1,failure),([],0,0),([(HIGH-LOW,128)],0,0),
                         ([(HIGH-LOW+1,128)],0,failure),([(4411296,128)],0,0),
                         ([(4411296,128)]*3,0,0),([(4411296,128)]*4,0,failure),
                         ([(4097,128),(HIGH-LOW-4224,128)],0,0),
                         ([(4097,128),(HIGH-LOW-4223,128)],0,failure)]:
        start()
        assert reply(d,s)==expected
        # Missing/mismatched slot, direction or codec must not release another owner.
        before = nodes()
        for keys in ((2,2,6),(3,1,6),(3,2,7)):
            assert run(0x90ac,OBJ,*keys)==0
            assert nodes()==before
        assert run(0x90ac,OBJ,3,2,6)==0 and nodes()==[(0,HIGH-LOW)]
        stop()

    start()
    from verify_gd13my_wrapper9 import parse, run as query
    packets = parse(root, dis)
    synthetic = [(512,4,17),(4096,16,2),(3072,16,2),(4411296,16,17)]
    body = unpack('<9I',cpu.mem_read(OBJ+0x1c,36))
    assert body==(6,2,3,800,480,800,480,800,480),body
    rows = query(packets,synthetic,body)
    assert reply([(512,4),(4411296,16),(47104,4)],rows=rows)==0
    assert nodes()==[(1,512),(1,4411296),(1,47104),(0,HIGH-LOW-4458912)]
    assert run(0x90ac,OBJ,3,2,6)==0 and nodes()==[(0,HIGH-LOW)]
    stop()

    start()
    chunk = 4411296
    for slot in (3,4,5):
        cpu.mem_write(REQUEST+0x74,pack('<I',slot))
        assert reply([(chunk,128)])==0
    assert run(0x90ac,OBJ,4,2,6)==0
    assert nodes()==[(1,chunk),(0,chunk+96),(1,chunk+96),(0,1445984)]
    cpu.mem_write(REQUEST+0x74,pack('<I',4))
    assert reply([(chunk+1,128)])==failure
    assert reply([(chunk,128)])==0
    for slot in (5,3,4):
        assert run(0x90ac,OBJ,slot,2,6)==0
    assert nodes()==[(0,HIGH-LOW)]
    stop()


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    if not __debug__:
        p.error('Requires assertions')
    p.add_argument('dis',type=Path)
    args = p.parse_args()
    verify(args.root,args.dis)
