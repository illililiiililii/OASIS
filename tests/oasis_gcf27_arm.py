"""Drive actual .061 NAVI shot/bitmap loader fragments using the ARM delta reader.
Only CE file and alloc boundaries are intercepted. No device or firmware changes.
"""
from collections import Counter
from struct import unpack_from, pack
import json
import sys
from hashlib import sha256
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R11, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC
import pefile
from oasis_delta27_arm import run
from oasis27_side import ROOT, EXE, app_files, load
from oasis27_delta import resources, index_layout


def verify(read, target, faults, activity, invalidate, *, indexed88=None, nav88=None):
    exe=next(b for p,b in app_files(*load(ROOT/'archive')) if p.lower()==EXE)
    assert sha256(exe).hexdigest()=='7720bd3b575142e5c6b1be95cf918e903af6ac4d5e4cf1007f57b09a7b0a5485'
    if nav88 is not None:
        # Only reuse the same CE parser addresses if the functions really match.
        def parser(blob):
            image=pefile.PE(data=blob,fast_load=True)
            return image.get_data(0x297d6c-image.OPTIONAL_HEADER.ImageBase,0x298350-0x297d6c)
        if indexed88 is None or not parser(exe) or parser(exe)!=parser(nav88):
            raise ValueError('unverified .061 parser')
        exe=nav88
    pe=pefile.PE(data=exe)
    base=pe.OPTIONAL_HEADER.ImageBase
    uncached=sys.argv[1:]==["--uncached"]
    assert uncached or not sys.argv[1:]
    u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    u.mem_map(0x280000,0x50000)
    u.mem_write(0x280000,pe.get_memory_mapped_image()[0x280000-base:0x2d0000-base])
    obj,frame,buffer=0x400000,0x402000,0x410000
    u.mem_map(obj,0x210000)
    handle=0x1234
    cursor=length=0
    stats=Counter()
    def hook(cpu,pc,size,unused):
        nonlocal cursor,length
        a,b,c,d=[cpu.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        if pc==0x2cf264:
            assert a==handle and c==0 and d in (0,1)
            cursor=(cursor if d else 0)+b
            assert cursor<len(target)
            ret=cursor
            stats['seek']+=1
        elif pc==0x2842a8:
            assert a==handle and cursor+c<=len(target) and c>0
            assert (frame-0x50<=b and b+c<=frame) or (b==buffer and c==length)
            if faults:
                read(cursor,c,False)
                ret=0
            else:
                pos=0
                while pos<c:
                    n=min(65536,c-pos)
                    if uncached: invalidate()
                    cpu.mem_write(b+pos,read(cursor+pos,n))
                    pos+=n
                cursor+=c
                cpu.mem_write(d,pack('<I',c))
                ret=1
                stats['reads']+=1
                stats['bytes']+=c
        elif pc==0x2844f4:
            assert 0<a<=0x200000
            length=a
            ret=buffer
        else:
            raise AssertionError(hex(pc))
        cpu.reg_write(UC_ARM_REG_R0,ret)
        cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))
    for address in (0x2cf264,0x2842a8,0x2844f4):
        u.hook_add(UC_HOOK_CODE,hook,begin=address,end=address)
    start,records=resources(target) if indexed88 is None else indexed88
    shots=index_layout(target)[3]
    first=unpack_from('<I',target,20)[0]
    u.mem_write(obj+8,pack('<I',handle))
    u.mem_write(obj+0x2c,pack('<II',first,start))
    def one(bitmap,off,entry):
        nonlocal length
        length=0
        u.reg_write(UC_ARM_REG_SP,frame-0x100)
        u.reg_write(UC_ARM_REG_R11,frame)
        if bitmap:
            u.reg_write(UC_ARM_REG_R0+6,obj)
            u.reg_write(UC_ARM_REG_R0+1,off-start)
            begin,end,fail,skip=0x2980d8,0x298200,0x298348,11 if entry[2] in (1,2,8) else 7
        else:
            u.reg_write(UC_ARM_REG_R0+5,obj)
            u.mem_write(frame-0x38,pack('<I',off-first))
            begin,end,fail,skip=0x297d6c,0x297e54,0x297e34,8
        u.emu_start(begin,fail if faults else end,count=500)
        assert u.reg_read(UC_ARM_REG_PC)==(fail if faults else end)
        if faults:
            assert length==0
            stats['read_failure']+=1
        else:
            assert length==len(entry)-skip and u.mem_read(buffer,length)==entry[skip:]
            stats['resource' if bitmap else 'shot']+=1
    faults.add('read')
    one(True,*records[0])
    one(False,first,shots[0])
    faults.clear()
    for j,entry in enumerate(shots):
        one(False,first+unpack_from('<I',target,44+j*20+16)[0],entry)
    for off,entry in records:
        one(True,off,entry)
    stats.update(activity)
    if indexed88 is not None: return dict(stats)
    print(json.dumps(stats,indent=2))


if __name__=='__main__':
    run(verify)
