"""Replay the .061 ARM DSP bridge transaction. Queue and IRQ are synthetic."""
from hashlib import sha256
from struct import pack, unpack, unpack_from
import json
import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_PC

BASE, DEVICE, STOP = 0x10000000, 0x30000000, 0x30001000
SP, APP, INPUT, OUTPUT = DEVICE+0xe000,DEVICE+0x100,DEVICE+0x200,DEVICE+0x220
SHARED, RETURN, COUNT = DEVICE+0x2000, DEVICE+0x3000, DEVICE+0x4000


def load(root,exports):
    raw = (root/'dsp_bridge.dll').read_bytes()
    assert sha256(raw).hexdigest()=='4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'
    pe = pefile.PE(data=raw)
    code = pe.get_memory_mapped_image()
    exports = json.loads(exports.read_bytes())['modules']['coredll.dll']['exports']
    names = {s['ordinal']:s['name'] for s in exports}
    table = {i.address:names.get(i.ordinal) for lib in pe.DIRECTORY_ENTRY_IMPORT
             if lib.dll.lower()==b'coredll.dll' for i in lib.imports}
    for thunk,name in [(0x258bf0,'WaitForMultipleObjects'),(0x258a70,'EventModify'),
                       (0x258a90,'LeaveCriticalSection'),(0x258aa0,'EnterCriticalSection'),
                       (0x258c30,'InterlockedCompareExchange'),(0x258c40,'InterlockedExchange')]:
        assert table[unpack_from('<I',code,thunk+12)[0]]==name
    return code


class Bridge:
    def __init__(self, code):
        c = self.c = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        c.mem_map(BASE, (len(code)+4095)&~4095)
        c.mem_write(BASE, code)
        c.mem_map(DEVICE, 0x10000)
        c.hook_add(UC_HOOK_CODE,self.hook)
        self.put(APP+4,DEVICE)
        self.put(DEVICE+0x544,0x88)
        self.put(BASE+0x25a2e0,0x77)
        self.put(BASE+0x25a188,0)
        self.put(BASE+0x25a290,SHARED,0x1000)
        self.put(BASE+0x25a300,DEVICE+0x5000)
        self.waits = []
        self.locked = False
        self.wait_context = None
        self.arrival = 0

    def put(self,a,*vals):
        self.c.mem_write(a,pack('<%dI'%len(vals),*vals))

    def word(self,a):
        return unpack('<I',self.c.mem_read(a,4))[0]

    def hook(self,c,pc,size,_):
        site = pc-BASE
        if site==0x255398:
            assert self.wait_context is not None and self.woken
            c.context_restore(self.wait_context)
            self.wait_context = None
            c.reg_write(UC_ARM_REG_R0,self.wait)
            c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))
            return
        if site<0x258000 and site!=0x256f2c:
            return
        a,b,d,n = [c.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        value = 0
        if site==0x258bf0:
            assert (a,d,n)==(2,0,10000) and self.locked
            assert (self.word(b),self.word(b+4))==(0x77,0x88)
            self.waits.append(n)
            value = self.wait
            if self.response:
                # Model the receiver just after a successful queue read.
                assert self.wait==1
                self.wait_context = c.context_save()
                self.woken = False
                c.mem_write(RETURN,self.response)
                self.put(SP-0x2000,self.arrival,self.tag,self.words,RETURN)
                c.reg_write(UC_ARM_REG_SP,SP-0x2000)
                c.reg_write(UC_ARM_REG_R0+5,DEVICE)
                c.reg_write(UC_ARM_REG_PC,BASE+0x25531c)
                return
        elif site==0x258c40:
            assert a==BASE+0x25a190+self.arrival*16 and b==1
            value = self.word(a)
            self.put(a,b)
        elif site==0x258a70:
            if self.wait_context is not None:
                assert a==0x88 and b==3
                self.woken = True
            else:
                assert a in (0x77,0x88) and b==2
            value = 1
        elif site in (0x258a90,0x258aa0):
            assert a==DEVICE+0x1c and self.locked==(site==0x258a90)
            self.locked = not self.locked
        elif site==0x258c30:
            assert a==BASE+0x25a190 and (b,d)==(0,1)
            value = self.word(a)
            if value==d:
                self.put(a,b)
        elif site==0x258f84:
            c.mem_write(a,bytes(c.mem_read(b,d)))
            value = a
        elif site==0x256f2c:
            assert self.word(b)==self.command and self.word(b+4)==len(self.payload)//2
            assert bytes(c.mem_read(SHARED,len(self.payload)))==self.payload
            value = 1
        elif site!=0x258b40:
            raise AssertionError(hex(site))
        c.reg_write(UC_ARM_REG_R0,value)
        c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))

    def transaction(self,payload,previous,slot,response,tag,wait=1,words=24):
        self.command = unpack_from('<H',payload)[0]
        self.payload,self.response,self.wait,self.tag,self.words = payload,response,wait,tag,words
        c = self.c
        c.mem_write(DEVICE+0x6000,payload)
        c.mem_write(DEVICE+0x7000,previous)
        self.put(INPUT,DEVICE+0x6000,len(payload),slot)
        self.put(OUTPUT,DEVICE+0x7000,len(previous),slot)
        self.put(COUNT,0)
        self.put(SP,OUTPUT,12,COUNT)
        for i,v in enumerate((APP,0x228080,INPUT,12)):
            c.reg_write(UC_ARM_REG_R0+i,v)
        c.reg_write(UC_ARM_REG_LR,STOP)
        c.reg_write(UC_ARM_REG_SP,SP)
        c.emu_start(BASE+0x255ba4,STOP,count=5000)
        assert c.reg_read(UC_ARM_REG_PC)==STOP and c.reg_read(UC_ARM_REG_SP)==SP
        assert not self.locked and self.word(DEVICE+0x548)==0
        assert self.word(COUNT)==0
        return c.reg_read(UC_ARM_REG_R0),bytes(c.mem_read(DEVICE+0x7000,len(previous)))
