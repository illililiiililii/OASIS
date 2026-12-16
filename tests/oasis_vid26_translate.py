"""Execute .061 ARM VID decode down to its outbound request. No mailbox or guest."""
from argparse import ArgumentParser
from pathlib import Path
from struct import unpack
import json
import pefile
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_PC
from oasis_vid24_static import VID, checked
from verify_gd13my_vid10 import Fixture, BASE, REQUEST, DEVICE, INIT, DECODE, CLEAN, FAIL

SRC, DST = 0x31000000, 0x32000000
PIN, POUT = 0x83600000, 0x8364b000


class Translate(Fixture):
    def __init__(self, code, fail=None, partial=False):
        self.calls, self.sent = [], []
        self.fail, self.partial = fail, partial
        super().__init__(code)
        self.c.mem_map(0xffffc000, 4096)
        self.set(0xffffcb04,4096,8)  # model only, page size and PFN shift
        self.set(BASE+0xf0bc,DEVICE+0x400)
        self.set(DEVICE+0x400,0x999)

    def hook(self,c,pc,size,user):
        site = pc-BASE
        if site == 0xa8f8:
            return  # do not use Fixture's identity VA mapping
        a,b,d,n = (c.reg_read(UC_ARM_REG_R0+i) for i in range(4))
        if site == 0xe164:
            assert b==4096 and n==2
            self.calls.append(a)
            ok = int(a!=self.fail)
            if ok or self.partial:
                self.set(d,{SRC:PIN,DST:POUT}[a]>>8)
        elif site == 0xe144 and b==0x228080 and self.word(d+4)==64:
            data = c.mem_read(self.word(d),64)
            tag,dst,_,src,length = unpack('<5I',data[:20])
            assert tag & 65535 == 0x803 and length==2517
            self.sent.append([src,dst])
            ok = 0  # reject transport, never hand invalid PAs to any DSP
        else:
            return super().hook(c,pc,size,user)
        c.reg_write(UC_ARM_REG_R0,ok)
        c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))


def run(path):
    code = pefile.PE(data=checked(path,VID)).get_memory_mapped_image()
    for fail,partial in ((None,False),(SRC,False),(DST,False),(DST,True)):
        v = Translate(code,fail,partial)
        assert v.io(INIT)==(1,0)
        v.set(REQUEST+0x20,SRC,0,2517,DST)
        result = v.io(DECODE)
        row = dict(failed_va=fail,partial=partial,calls=v.calls,sent=v.sent,io=result)
        print(json.dumps(row))
        assert v.calls==[DST,SRC] and result==(0,FAIL)
        assert v.sent==[[0 if fail==SRC else PIN,0 if fail==DST and not partial else POUT]]

    # Model two separate OS handles. This tests the driver's slot namespace
    # only. It does not establish whether the CE device manager admits both.
    v = Translate(code)
    assert v.io(INIT)==(1,0)
    first = v.handle
    v.handle = v.run(0x9c68,DEVICE)
    assert first!=v.handle and v.io(INIT)==(1,0) and v.active()==[1,2]
    v.set(REQUEST+0x20,SRC,0,2517,DST)
    result = v.io(DECODE,1)
    print(json.dumps(dict(second_decodes_first=result,sent=v.sent)))
    assert result==(0,FAIL) and v.sent==[[PIN,POUT]]
    result = v.io(CLEAN,1)
    print(json.dumps(dict(second_cleans_first=result,remaining=v.active(),pool=v.used())))
    assert result[0]==1 and v.active()==[2] and v.used()==[(2,4096)]
    assert v.io(CLEAN,2)[0] and not v.active() and not v.used()
    v.close()
    v.handle = first
    v.close()


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('dll', type=Path)
    if not __debug__:
        p.error('enable assertions')
    run(p.parse_args().dll)
