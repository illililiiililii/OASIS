"""Offline .061 videodev ARM dispatcher. Simulated DSP I/O, no display or DMA."""
import argparse
from verify_gd13my_bridge10 import Bridge, load
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack
import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_PC

BASE, OBJ, DEVICE, REQUEST, STOP = 0x10000000, 0x20000000, 0x20001000, 0x20002000, 0x20003000
SP, RESULT = OBJ+0xf000, REQUEST+0x300
LOW, HIGH = 0x82800000, 0x83600000
INIT, DECODE, CLEAN = 0x220808, 0x22080c, 0x220810
FAIL = 0x80004005


class Fixture:
    def __init__(self, code):
        self.bridge = None
        c = self.c = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        c.mem_map(BASE, (len(code)+4095)&~4095)
        c.mem_write(BASE, code)
        c.mem_map(OBJ, 0x10000)
        self.alloc, self.events, self.lock = {}, set(), []
        self.cursor, self.counter = OBJ+0x4000, 64
        self.commands = []
        self.mode = 'ok'
        self.rows = [(4096,128)]
        c.hook_add(UC_HOOK_CODE,self.hook)
        self.set(BASE+0xf0bc, DEVICE, OBJ)
        self.set(DEVICE,self.word(BASE+0x9ccc))
        self.set(REQUEST,6,0,800,480,0,800,480,1600)
        self.run(0x8e78,OBJ,LOW,HIGH)
        self.handle = self.run(0x9c68,DEVICE)
        assert self.handle

    def word(self, addr):
        return unpack('<I',self.c.mem_read(addr,4))[0]

    def set(self, addr, *words):
        self.c.mem_write(addr,pack('<%dI'%len(words),*words))

    def run(self,rva,*args):
        c = self.c
        for i,arg in enumerate(args[:4]):
            c.reg_write(UC_ARM_REG_R0+i,arg)
        self.set(SP,*args[4:])
        c.reg_write(UC_ARM_REG_SP,SP)
        c.reg_write(UC_ARM_REG_LR,STOP)
        c.emu_start(BASE+rva,STOP,count=30000)
        assert c.reg_read(UC_ARM_REG_PC)==STOP and c.reg_read(UC_ARM_REG_SP)==SP
        assert not self.lock
        return c.reg_read(UC_ARM_REG_R0)

    def hook(self,c,pc,size,_):
        site = pc-BASE
        if site<0xe000 and site not in (0xab38,0xa8f8):
            return
        a,b,d,n = [c.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        value = 0
        if site in (0xe668,0xe628,0xe0c4):
            length = b if site==0xe0c4 else a
            assert length in (16,0x168,0x2c)
            value = self.cursor
            self.cursor += (length+15)&~15
            assert self.cursor<SP-4096
            self.alloc[value] = length
        elif site in (0xe658,0xe638,0xe114):
            del self.alloc[a]
        elif site==0xe064:
            self.counter += 1
            value = self.counter
            self.events.add(value)
        elif site==0xe074:
            self.events.remove(a)
        elif site==0xe618:
            c.mem_write(a,bytes([b])*d)
        elif site==0xe648:
            c.mem_write(a,bytes(c.mem_read(b,d)))
        elif site==0xe0f4:
            self.lock.append(a)
        elif site==0xe0d4:
            assert a==self.lock.pop()
        elif site in (0xe0b4,0xe124):
            assert a==DEVICE+4
            self.set(a,self.word(a)+(1 if site==0xe0b4 else -1))
        elif site==0xab38:
            # Model a successful capability lookup without creating a DSP context.
            self.set(a+8,0xffffffff)
        elif site==0xa8f8:
            value = a
        elif site==0xe144:
            assert b==0x228080 and n==12
            sp = c.reg_read(UC_ARM_REG_SP)
            out = self.word(sp)
            assert self.word(sp+4)==12
            tx,ts,slot = unpack('<3I',c.mem_read(d,12))
            rx,rs,other = unpack('<3I',c.mem_read(out,12))
            assert slot==other==self.word(REQUEST+0x74)
            self.commands.append((ts,rs,slot))
            value = 1
            if ts==0x60:
                assert rs==0xe0 and rx==OBJ+0x78
                self.set(rx+16,len(self.rows),0)
                for i,(amount,align) in enumerate(self.rows):
                    self.set(rx+24+20*i,1,amount,align,0,0)
            elif ts==0x12c:
                assert rs==0xdc
                if self.mode=='bind-fail':
                    value = 0
            elif ts==0xe0:
                assert rs==0xc
                if self.mode=='init-fail':
                    value = 0
            else:
                assert (ts,rs)==(64,48)
                assert self.bridge and len(self.lock)==1
                assert self.word(tx)&0xffff==0x803
                value,data = self.bridge.transaction(bytes(c.mem_read(tx,ts)),
                    bytes(c.mem_read(rx,rs)),slot,*self.case)
                c.mem_write(rx,data)
        elif site!=0xe084:
            raise AssertionError(hex(site))
        c.reg_write(UC_ARM_REG_R0,value)
        c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))

    def io(self,op,slot=None):
        if slot is not None:
            self.set(REQUEST+0x74,slot)
        self.set(RESULT,0xdededede)
        ok = self.run(0x9cd0,self.handle,op,REQUEST,0x22c,RESULT,4,0)
        return ok,self.word(RESULT)

    def active(self):
        return [i+1 for i in range(16) if self.word(DEVICE+0x4c+4*i)]

    def used(self):
        p = self.word(OBJ+0x6f4)
        result = []
        while p:
            assert self.alloc[p]==0x2c
            if self.word(p+8):
                result.append((self.word(p+12),self.word(p+32)))
            p = self.word(p+4)
        return result

    def close(self):
        assert self.run(0xa42c,self.handle)==1


def verify(root,exports):
    raw = (root/'videodev.dll').read_bytes()
    assert sha256(raw).hexdigest()=='8ea6bc31284d8225680ff0dad537e037df2126f7bdf05de490739c7771787ebf'
    code = pefile.PE(data=raw).get_memory_mapped_image()
    for mode,steps in [('oom',1),('bind-fail',2),('init-fail',3),('ok',3)]:
        for clean in (False,True):
            f = Fixture(code)
            f.mode = mode
            if mode=='oom':
                f.rows.append((HIGH-LOW,128))
            assert f.io(INIT)==((1,0) if mode=='ok' else (0,FAIL))
            assert len(f.commands)==steps and f.active()==[1]
            if clean:
                assert f.io(CLEAN)==(1,0xdededede)
            f.close()
            assert f.active()==([] if clean else [1])
            assert f.used()==([] if clean else [(1,4096)])
            assert len(f.events)==(0 if clean else 2)
            assert len(f.commands)==steps
        print(mode, 'explicit cleanup vs close OK')

    f = Fixture(code)
    f.rows.append((HIGH-LOW,128))
    for slot in range(1,17):
        assert f.io(INIT)==(0,FAIL) and f.word(REQUEST+0x74)==slot
    assert f.io(INIT)==(0,0x8007000e) and len(f.commands)==16
    assert len(f.active())==16 and len(f.used())==16 and len(f.events)==32
    print('16 partial allocations, 17th rejected')
    for slot in range(1,17):
        assert f.io(CLEAN,slot)==(1,0xdededede)
    assert not f.active() and not f.used() and not f.events
    f.close()

    f = Fixture(code)
    assert f.io(INIT)==(1,0)
    assert f.io(CLEAN,17)==(1,0xdededede)
    assert f.active()==[1] and f.used()==[(1,4096)]
    f.set(REQUEST,7)
    assert f.io(CLEAN,1)==(1,0xdededede)
    assert not f.active() and f.used()==[(1,4096)]
    print('invalid slot and wrong codec both return TRUE with residual resources')
    f.close()

    f = Fixture(code)
    assert f.io(INIT)==(1,0)
    first = f.handle
    f.handle = f.run(0x9c68,DEVICE)
    assert f.handle!=first and f.io(INIT)==(1,0)
    assert f.active()==[1,2] and f.used()==[(1,4096),(2,4096)]
    assert f.io(CLEAN,2)==(1,0xdededede)
    assert f.active()==[1] and f.used()==[(1,4096)]
    f.close()
    f.handle = first
    assert f.io(CLEAN,1)==(1,0xdededede) and not f.active() and not f.used()
    f.close()
    print('two open contexts, matching keys released independently')

    dsp = load(root,exports)
    def reply(status):
        return pack('<12I',0,status,0,0,0,0x1122,0x12345678,0,0,0,0,0)

    for label,data,tag,wait,words,ok in [
            ('other queue',reply(0),0x4803,1,24,0),
            ('pending old queue',reply(1),0x4803,1,24,1),
            ('reference',reply(0),0x4803,1,24,1),
            ('status65',reply(0x65),0x4803,1,24,1),
            ('other opcode',reply(0),0x4802,1,24,1),
            ('short metadata',reply(0),0x4803,1,2,1),
            ('clear reply bit',reply(0),0x803,1,24,0),
            ('empty',None,0x4803,1,24,0),
            ('timeout',None,0x4803,258,24,0),
            ('event zero',None,0x4803,0,24,0)]:
        f = Fixture(code)
        assert f.io(INIT)==(1,0)
        f.bridge = Bridge(dsp)
        if label in ('other queue','pending old queue'):
            f.bridge.arrival = 1
        if label=='pending old queue':
            # Old independent response still pending in default queue.
            prior = 0x30008000
            f.bridge.c.mem_write(prior,reply(0))
            f.bridge.put(0x1025a190,1,0x4803,24,prior)
        f.case = (data,tag,wait,words)
        f.set(REQUEST+4,0xffffffff)
        f.set(REQUEST+0x20,0x33000000,0,4096,0x34000000)
        result = f.io(DECODE)
        assert result==((1,0) if ok else (0,FAIL)),(label,result)
        assert f.bridge.waits==[10000]
        if ok:
            assert f.word(REQUEST+4)==(0x65 if label=='status65' else 0)
            assert (f.word(REQUEST+0x38),f.word(REQUEST+0x3c))==(0x12345678,0x1122)
            if label=='pending old queue':
                assert f.bridge.word(0x1025a1a0)==1
                print(label, result, 'old status 0 consumed, newer status 1 pending')
                continue
            # Change input address and size. Replay the old response, no frame write.
            f.set(REQUEST+0x20,0x33004000,0,8192)
            f.set(REQUEST+4,0xffffffff)
            assert f.io(DECODE)==(1,0) and f.word(REQUEST+0x38)==0x12345678
            assert f.word(REQUEST+0x24)==0x33004000
        else:
            f.case = (reply(0),0x4803)
            assert f.io(DECODE)==(0,FAIL) and f.bridge.waits==[10000]
        print(label, result, 'wait arguments',f.bridge.waits)


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path)
    if not __debug__:
        ap.error('Requires assertions')
    ap.add_argument('exports',type=Path)
    args = ap.parse_args()
    verify(args.root,args.exports)
