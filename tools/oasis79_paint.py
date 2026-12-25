"""One offline .061 producer observation. Never write guest RAM or change timing."""
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR
from oasis79_copy import Copy, launch, pa

# Hypothesis from copy79b. A different mapping is inconclusive, not a pass.
VA = 0xd65b0000
ROWS = (4,92,240,409)


class Paint(Copy):
    def begin79(self):
        super().begin79()
        self.painted=set()
        for row in ROWS:
            va=VA+1600*row+160
            physical=pa(self.cpu,va)
            self.log79('candidate',row=row,va=va,pa=physical)
            for addr in {va,physical}:
                if addr is not None:
                    self.hooks.append(self.cpu.hook_add(UC_HOOK_MEM_WRITE,self.paint79,
                        (row,va),begin=addr,end=addr+7))

    def paint79(self,c,kind,addr,size,value,ctx):
        if len(self.painted)>=48:
            return
        row,va=ctx
        src=pa(c,va)
        if src is None or not self.contains_ram(src,8):
            return
        offset=addr-(va if va<=addr<va+8 else src)
        if not 0<=offset<8:
            return
        pc=c.reg_read(UC_ARM_REG_PC)
        lr=c.reg_read(UC_ARM_REG_LR)
        key=not offset%2 and size>=2 and (value&65535)==0xf818
        zero=value==0
        event=(row,pc,lr,key,zero,src)
        if event not in self.painted:
            self.painted.add(event)
            self.log79('paint',row=row,pc=hex(pc),lr=hex(lr),code=pa(c,pc),pa=src,
                       offset=offset,size=size,key=key,zero=zero)


if __name__=='__main__':
    launch(Paint)
