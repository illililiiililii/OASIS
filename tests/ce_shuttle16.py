"""OASIS .061: trace pointer publication across simulated DSP-alive and pool conditions."""
from pathlib import Path
from hashlib import sha256
import pefile
import sys
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from ce_dsp15 import BASE, QUEUE, SHARED, Handshake, load, Pipe, REQUEST, INIT, DECODE, response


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


def coupled(root, exports, dis):
    # Independent expected addresses, never derive the oracle from the DLL response.
    raw=(root/'videodev.dll').read_bytes()
    assert sha256(raw).hexdigest()=='8ea6bc31284d8225680ff0dad537e037df2126f7bdf05de490739c7771787ebf'
    code=pefile.PE(data=raw).get_memory_mapped_image()
    dsp=load(root,exports)
    body=response(root,dis)
    for base in (0x10000000,0x83c00000):
        for block,offset in [(0x410,0),(0x420,0x18),(0x600,0x1f8)]:
            h=Probe(dsp,(block,),base)
            h.expected_cpu=SHARED+offset
            h.expected_alias=base+(SHARED-QUEUE)+offset
            assert h.start(303)==1 and h.polls==303
            assert h.word(BASE+0x25a290)==h.expected_cpu
            assert h.word(BASE+0x25a294)==h.expected_alias
            pair=list(h.writes)
            f=Pipe(code,dsp,body,None,None)
            f.bridge=h
            f.set(REQUEST,6,0,800,480,0,800,480,1600)
            assert f.io(INIT)==(1,0)
            f.set(REQUEST+0x20,0x33000000,0,4096,0x34000000)
            assert f.io(DECODE)==(1,0)
            assert len(f.trace)==5 and h.posts==[0]*5 and h.writes==pair
    print('6 coupled synthetic address cases, 30 stock ARM command posts, no actual DSP')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    verify(load(Path(sys.argv[1]),Path(sys.argv[2])))
    if len(sys.argv)==4:
        coupled(*map(Path,sys.argv[1:]))
