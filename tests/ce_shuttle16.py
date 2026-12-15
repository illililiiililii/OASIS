"""OASIS .061: trace pointer publication across simulated DSP-alive and pool conditions."""
from pathlib import Path
import sys
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from ce_dsp15 import BASE, QUEUE, SHARED, Handshake, load


class Probe(Handshake):
    def __init__(self, code, blocks, alias):
        super().__init__(code)
        self.blocks, self.alias = blocks, alias
        self.writes=[]
        pair=BASE+0x25a290
        self.c.hook_add(UC_HOOK_MEM_WRITE,self.trace_pair,begin=pair,end=pair+7)

    def trace_pair(self,c,access,address,size,value,user):
        assert size==4
        self.writes.append((c.reg_read(UC_ARM_REG_PC)-BASE,address-BASE,value))

    def hook(self,c,pc,size,user):
        if pc==BASE+0x257064:
            # Private ARM RAM. Only vary the pool shape and DSP address base.
            self.put(QUEUE+0x34,SHARED-8 if self.blocks else 0,self.alias)
            for i,length in enumerate(self.blocks):
                head=SHARED-8+i*0x1000
                self.put(head,length,head+0x1000 if i+1<len(self.blocks) else 0)
        super().hook(c,pc,size,user)


def verify(code):
    cases=[((),0),((0x40c,),0),((0x300,0x300),0),((0x410,),SHARED),
           ((0x420,),SHARED+0x18),((0x600,0x410),SHARED+0x1000),
           ((0x600,0x420),SHARED+0x1018)]
    for alias in (0x10000000,0x83c00000):
        for blocks,want in cases:
            test=Probe(code,blocks,alias)
            ok=test.start(1)
            assert ok==bool(want)
            expected=[(0x257078,0x25a290,0),(0x257080,0x25a294,0),(0x25708c,0x25a290,want)]
            if want:
                expected.append((0x2570a0,0x25a294,alias+want-QUEUE))
            assert test.writes==expected,(blocks,test.writes,expected)
    for ack in (304,None):
        test=Probe(code,(0x600,),0x10000000)
        assert test.start(ack)==0 and test.polls==303 and not test.writes
    print("14 stock allocator and alias checks, 2 timeout checks passed (synthetic pool, no DSP)")


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    verify(load(Path(sys.argv[1]),Path(sys.argv[2])))
