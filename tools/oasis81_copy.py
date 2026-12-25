"""Offline .061 counterfactual. Call the stock opaque sibling for one verified draw.
No CE image edits, driver hooks, framebuffer writes or live phone entry point.
"""
from struct import unpack
from unicorn.arm_const import UC_ARM_REG_R0 as R, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_PC
from oasis81_gdi import Profile, launch, pa
from oasis80_producer import INNER


class Compare(Profile):
    fill81 = layer81 = None
    done81 = False

    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        from unicorn import UC_HOOK_CODE
        self.cpu.hook_add(UC_HOOK_CODE,self.fill_result,begin=0x78d3c,end=0x78d3c)

    def fill_result(self,c,pc,size,ctx):
        if self.fill81 and c.reg_read(UC_ARM_REG_SP)==self.fill81[0]:
            self.fill81=(*self.fill81[:3],c.reg_read(R))

    def observe80(self,c,pc,size,ctx):
        prev=self.sample80
        super().observe80(c,pc,size,ctx)
        if self.done81 or prev==self.sample80:
            return
        def read(addr,n):
            p=pa(c,addr)
            if not p or not self.contains_ram(p,n) or pa(c,addr+n-1)!=p+n-1:
                raise ValueError('unconfirmed draw data')
            return bytes(c.mem_read(p,n))
        def word(a):
            return int.from_bytes(read(a,4),'little')
        sp=c.reg_read(UC_ARM_REG_SP)
        dc,x,y,w=[c.reg_read(R+i) for i in range(4)]
        if pc==0x78d38:
            self.fill81=(sp,dc,c.reg_read(R+4),0)
            self.layer81=None
        elif pc==0x78db4:
            self.layer81=(sp,dc,x)
        elif pc==0x7f014:
            self.done81=True
            node=c.reg_read(R+6)
            renderer=word(self.owner80+0x2c)
            args=unpack('<5I',read(sp,20))
            h,bitmap,sx,sy,key=args
            checks=dict(
                first=word(self.owner80+0x30)==0,
                fill=self.fill81==(sp+48,dc,renderer,1),
                layer=self.layer81==(sp+48,node,dc) and bool(dc),
                rect=(x,y,w,h,sx,sy,key)==(0,0,800,480,0,0,0xc600ff),
                back=unpack('<4I',read(renderer+0x1c,16))==(0,0,800,480),
                single=word(renderer+0x64)==0 and word(renderer+0x6c)==1,
                binding=word(renderer+0x68)==node and word(node+4)==3 and
                        word(node+0x3c)==0 and bitmap and bool(word(bitmap+5)),
                code=read(0x78050,12).hex()=='f0432de914d04de20370a0e1' and
                     read(0x780e0,12).hex()==INNER[0x780e0])
            self.log79('compare81',checks=checks)
            if all(checks.values()):
                c.reg_write(UC_ARM_REG_LR,pc+4)
                c.reg_write(UC_ARM_REG_PC,0x78050)


if __name__=='__main__':
    launch(Compare,map65=20)
