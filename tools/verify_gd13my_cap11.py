"""Offline .061 capability gate: C64x+ response stores to ARM VID_IOControl."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
from struct import pack_into, unpack_from

import pefile
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR
from verify_gd13my_dsp7 import payload, disassemble
from verify_gd13my_vid10 import Fixture, BASE, DEVICE, REQUEST, INIT, CLEAN
from verify_gd13my_bridge10 import Bridge, load


def response(root,dis):
    raw = (root/'dsp_bridge.dll').read_bytes()
    assert sha256(raw).hexdigest()=='4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'
    assert sha256(dis.read_bytes()).hexdigest()=='0c13e892c1206d068dd2bf0105a63b54fba192675fbd95e58a21737e13a10272'
    seg = payload(raw)
    address = 0x83d76940
    ins = disassemble(dis,seg[address],address,0x83d913c8,0x83d915bc)
    sp = bytearray(1064)
    touched = set()
    reg = {}
    for line in ins:
        if 'header' in line or ' nop ' in line:
            continue
        _,op,unit,args = line.split()
        src,*params = args.split(',')
        if op.startswith('st'):
            pos = int(re.fullmatch(r'\*\+b15\((\d+)\)',params[0])[1])
            size = {'stw':4,'sth':2,'stb':1}[op]
            sp[pos:pos+size] = reg[src].to_bytes(4,'little')[:size]
            touched.update(range(pos,pos+size))
            continue
        dst = params[-1]
        if op=='mvk':
            reg[dst] = int(src)&0xffffffff
        elif op=='mvkh':
            reg[dst] = int(src)|(reg[dst]&65535)
        elif op=='mv':
            reg[dst] = reg[src]
        elif op=='set':
            assert params[0]==params[1]
            reg[dst] = reg[src]|(1<<int(params[0]))
        elif op=='or':
            reg[dst] = int(src)|reg[params[0]]
        else:
            raise AssertionError(line)
    assert set(range(524,580))<=touched
    data = sp[520:580]
    assert unpack_from('<HBBII',data,4)==(6,2,61,0,0x3a1f9)
    return data


class Capability(Fixture):
    def hook(self,c,pc,size,user):
        site = pc-BASE
        if site==0xab38:
            return  # Run the actual GET_CAPABILITY branch.
        if site==0xe668 and c.reg_read(UC_ARM_REG_R0)==0x5c:
            addr = self.cursor
            self.cursor += 0x60
            self.alloc[addr] = 0x5c
            c.reg_write(UC_ARM_REG_R0,addr)
            c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))
            return
        if site==0xe144:
            tx = self.word(c.reg_read(UC_ARM_REG_R0+2))
            if self.word(tx)==0x40a00:
                out = self.word(c.reg_read(UC_ARM_REG_SP))
                rx = self.word(out)
                assert self.word(out+4)==60 and self.word(out+8)==0
                ok,data = self.bridge.transaction(bytes(c.mem_read(tx,4)),bytes(60),0,
                                                  bytes(self.data),0x4a00,1,30)
                assert ok and data[4:]==self.data[4:]
                c.mem_write(rx,data)
                c.reg_write(UC_ARM_REG_R0,ok)
                c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))
                return
            if self.word(tx)&0xffff==0xb00:
                self.query = unpack_from('<11I',c.mem_read(tx+4,44))
        super().hook(c,pc,size,user)


def verify(root,dis,exports):
    raw = (root/'videodev.dll').read_bytes()
    assert sha256(raw).hexdigest()=='8ea6bc31284d8225680ff0dad537e037df2126f7bdf05de490739c7771787ebf'
    code = pefile.PE(data=raw).get_memory_mapped_image()
    dsp = load(root,exports)
    body = response(root,dis)
    f = Capability(code)
    mask = unpack_from('<I',body,12)[0]
    for codec in range(1,21):
        enable = sum(1<<b for b in range(32) if not f.run(0x98cc,0,1<<b,codec))
        init,decode = [f.run(rva,0,codec) for rva in (0x97a4,0x9838)]
        assert f.run(0x98cc,0,mask,codec)==(0 if mask&enable else 0x80004001)
        print(codec,hex(enable),hex(mask&enable),hex(init),hex(decode))
        assert (init==0x802)==(decode==0x803)==(codec==6)
        if codec==6:
            assert enable==0xc1001 and mask&enable==1

    for w,h in [(320,240),(720,480),(800,480),(801,480),(960,400)]:
        for test in [mask,mask&~1]:
            f = Capability(code)
            f.bridge = Bridge(dsp)
            f.data = body.copy()
            pack_into('<I',f.data,12,test)
            f.set(REQUEST,6,0,w,h,0,w,h,2*w)
            result = f.io(INIT)
            assert f.bridge.waits==[10000]
            assert f.active()==[1]
            if test==mask:
                assert result==(1,0) and len(f.commands)==3
                assert f.query==(6,2,1,w,h,w,h,w,h,1,5 if w*h<=384000 else 3),f.query
                assert f.used()==[(1,4096)]
            else:
                assert result==(0,0x80004001) and not f.commands and not f.used()
            print(w,h,hex(test),hex(result[1]),'subsequent requests',len(f.commands))
            assert f.io(CLEAN)==(1,0xdededede)
            f.close()
            assert not f.active() and not f.used() and not f.events and not f.word(DEVICE+4)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('root','dis','exports'):
        p.add_argument(key,type=Path)
    if not __debug__:
        p.error('Requires assertions')
    args = p.parse_args()
    verify(args.root,args.dis,args.exports)
