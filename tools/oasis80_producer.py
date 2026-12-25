"""PC-only .061 paint producer. Observe renderer state without writing guest memory."""
import sys
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_LR, UC_ARM_REG_SP
from oasis79_copy import pa, launch
from oasis80_clock import GuestCamera

SITES = {
    0x5314c:'30402de90240a0e10050a0e1', 0x53168:'c2af00eb2c3095e50020a0e3',
    0x5317c:'bdaf00eb000054e308009515', 0x53180:'000054e3080095150020a013',
    0x53194:'3080bde80000a0e30ef0a0e1', 0x53780:'303094e5081094e52c0094e5',
    0x78d38:'c12200eb443094e5000053e3', 0x78db4:'511800eb683094e5030086e0',
    0x790e0:'fb2100eb0b10a0e10500a0e1', 0x79104:'0130a0e3343084e514d08de2',
}


# Bracket the calls inside the layer draw separately. r4 is no longer the
# renderer in a nested GDI call. Bind these samples to the parent draw stack.
INNER = {
    0x7ef9c:'2be4ffeb090000eac638a0e3', 0x7efc0:'1f0a00eb0400a0e1f10900eb',
    0x7efc4:'0400a0e1f10900eb300096e5', 0x7f014:'78e4ffeb100000ea300096e5',
    0x7f05c:'fbe3ffeb000058e30c009605', 0x780e0:'fb2500eb0040a0e10600a0e1',
    0x780e4:'0040a0e10600a0e10510a0e1', 0x78290:'e72500eb0040a0e10600a0e1',
    0x78294:'0040a0e10600a0e10510a0e1', 0x78db8:'683094e5030086e0181900eb',
    0x78dec:'4c3094e5000053e30f00000a', 0x79090:'343094e5000053e31900000a',
}


class Producer(GuestCamera):
    layers80 = False

    def __init__(self,*args,**kw):
        super().__init__(*args,**kw)
        self.owner80 = None
        self.sample80 = 0
        self.stack80 = None
        self.sites80 = SITES | INNER if self.layers80 else SITES
        for pc in self.sites80:
            self.cpu.hook_add(UC_HOOK_CODE,self.observe80,begin=pc,end=pc)

    def observe80(self,c,pc,size,ctx):
        if not getattr(self,'reverse64',False) or self.sample80>=96:
            return

        def read(addr,n=4):
            if not addr or addr<0 or addr+n>0x100000000:
                return None
            start=pa(c,addr)
            if (start is None or not self.contains_ram(start,n)
                    or pa(c,addr+n-1)!=start+n-1):
                return None
            return bytes(c.mem_read(start,n))

        def word(addr,offset):
            val=read(addr+offset) if addr else None
            return None if val is None else int.from_bytes(val,'little')

        if read(pc,12)!=bytes.fromhex(self.sites80[pc]):
            return
        args=[c.reg_read(UC_ARM_REG_R0+i) for i in range(3)]
        if self.layers80:
            sp=c.reg_read(UC_ARM_REG_SP)
            if pc in INNER:
                if self.stack80 is None or not 0<=self.stack80-sp<=1024:
                    return
                self.sample80+=1
                self.log79('layer80',pc=hex(pc),args=args,depth=self.stack80-sp)
                return
            if pc==0x790e0:
                self.stack80=None
        if pc==0x53780:
            self.owner80=c.reg_read(UC_ARM_REG_R4)
        owner=(args[0] if pc==0x5314c else c.reg_read(UC_ARM_REG_R5)
               if pc<0x53780 else self.owner80)
        renderer=word(owner,0x2c)
        if pc>=0x78d38 and (not renderer or renderer!=c.reg_read(UC_ARM_REG_R4)):
            return
        if self.layers80 and pc==0x78db4:
            self.stack80=sp
        node=word(renderer,0x68)
        self.sample80+=1
        self.log79('producer',pc=hex(pc),lr=hex(c.reg_read(UC_ARM_REG_LR)),args=args,
                   owner=owner,renderer=renderer,painted=word(owner,0x30),
                   buffered=word(renderer,0x34),layers=word(renderer,0x44),
                   node=node,count=word(renderer,0x6c),flags=word(node,4))


if __name__=='__main__':
    if sys.argv[1:2]==['--layers']:
        Producer.layers80=True
        del sys.argv[1]
    launch(Producer,map65=20)
