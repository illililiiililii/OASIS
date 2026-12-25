"""Run the isolated PC AV candidate without mutating registers or display state."""
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP
from oasis80_producer import SITES
from oasis81_gdi import Profile, launch


class Av81(Profile):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        self.guard81=None
        self.cpu.hook_add(UC_HOOK_CODE,self.condition81,begin=0xaf060,end=0xaf1a0)

    def condition81(self,c,pc,size,ctx):
        if self.stack80 is None or c.reg_read(UC_ARM_REG_SP)!=self.stack80:
            return
        if pc in (0xaf194,0xaf19c):
            self.log79('branch81',selected=pc==0xaf194,prior=hex(self.guard81 or 0))
        self.guard81=pc

    def observe80(self,c,pc,size,ctx):
        before=self.sample80
        super().observe80(c,pc,size,ctx)
        if self.sample80!=before and pc==0x78d38:
            # Candidate calls the stock layer from the verified first fill.
            self.stack80=c.reg_read(UC_ARM_REG_SP)


if __name__=='__main__':
    SITES[0x78d38]='c12200ebc7d800ea000053e3'
    launch(Av81,map65=27)
