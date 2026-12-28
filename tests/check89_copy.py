"""Observe (never hook) the .061 final SRCCOPY loop on existing device service boundaries."""
import sys
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_PC, UC_ARM_REG_LR
from oasis79_key import pa
import check89_live as live


class Source(live.Origin89):
    copying=False
    samples=0
    def observe(self,c,pc,size,ctx):
        prev=self.sample80
        super().observe(c,pc,size,ctx)
        if self.sample80!=prev and pc in (0x790e0,0x79104):
            self.copying=pc==0x790e0

    def mark(self,pc,edge):
        if self.samples>=2048:
            raise ValueError('unexpected copy loop')
        self.samples+=1
        cpu=self.cpu
        meta=dict(pc=pc,lr=cpu.reg_read(UC_ARM_REG_LR),units=self.clock_units,
                  edge=edge,copy=self.copying)
        if self.copying and (0xc08ea130<=pc<=0xc08ea1ec or 0xc08e9ef0<=pc<=0xc08e9f0c):
            regs=[cpu.reg_read(UC_ARM_REG_R0+i) for i in range(10)]
            meta.update(registers=regs,dst=pa(cpu,regs[4]),src=pa(cpu,regs[6]))
        self.log79('cursor',**meta)

    def service_block(self,cpu,address,size,data):
        if self.copying and not self.complete89:
            self.mark(address,'service')
        super().service_block(cpu,address,size,data)

    def sample_panel(self,edge):
        if edge=='camera' and not self.complete89:
            self.mark(self.cpu.reg_read(UC_ARM_REG_PC),edge)
        super().sample_panel(edge)


def run(tag,source):
    if (not __debug__ or len(sys.argv)!=3 or source not in ('stock','rear89','normalrear89') or
            not tag.startswith('compare89cursor') or not tag.isalnum()):
        raise ValueError('separate virtual capture only')
    orig=live.Origin89
    try:
        live.Origin89=Source
        live.run(source,'original','26','trace',tag,'panel')
    finally:
        live.Origin89=orig


if __name__=='__main__':
    run(*sys.argv[1:])
