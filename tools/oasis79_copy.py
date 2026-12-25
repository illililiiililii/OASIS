"""Observe source bytes during the .061 DDI store, even in warm translated code."""
import json
import sys
from unicorn.arm_const import UC_ARM_REG_R4, UC_ARM_REG_R6, UC_ARM_REG_PC, UC_ARM_REG_LR
from oasis79_key import Probe, home, phone, pa, acquisition, explain


class Copy(Probe):
    def write79(self,c,kind,addr,size,value,ctx):
        n=len(self.seen)
        super().write79(c,kind,addr,size,value,ctx)
        if len(self.seen)==n or size!=8 or c.reg_read(UC_ARM_REG_PC) not in (0xc08ea168,0xc08ea16c):
            return
        # .061 A168 loads 64 bytes with writeback. Do not infer a source
        # address from the key value: it can cover the entire rectangle.
        row,expected=ctx
        start=c.reg_read(UC_ARM_REG_R4)
        src=c.reg_read(UC_ARM_REG_R6)-64
        dstpa=pa(c,start)
        offset=addr-start
        if not 0<=offset<=56 and dstpa is not None:
            offset=(addr if addr==expected else pa(c,addr))-dstpa
        sample=None
        match=False
        if 0<=offset<=56 and src>=0:
            sample=pa(c,src+offset)
            if (sample is not None and self.contains_ram(sample,8)
                    and pa(c,src+offset+7)==sample+7):
                match=int.from_bytes(c.mem_read(sample,8),'little')==value&0xffffffffffffffff
        self.log79('source',row=row,offset=offset,va=hex(src),pa=sample,
                   dest=dstpa,match=match,lr=hex(c.reg_read(UC_ARM_REG_LR)))


def launch(probe, *, map65=20):
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isascii() or not sys.argv[1].isalnum():
        raise ValueError('new offline run name required')
    tag=sys.argv[1]
    home.Home=probe
    sys.argv[1:]=['--preview66',tag]
    phone.main(audio50='claim56',offline55=tag,map65=map65)
    folder=home.lab.WORK/'astra62'/tag
    rows=[json.loads(s) for s in (folder/'camera78.jsonl').read_text().splitlines()]
    print(explain(rows))
    from oasis79_order import read,order
    # A good LCD does not by itself prove that a source tap fired.
    print(order(*read(folder))['copy'])
    acquisition([r for r in rows if r.get('seq',0)<=8])
    acquisition(rows)


if __name__=='__main__':
    launch(Copy)
