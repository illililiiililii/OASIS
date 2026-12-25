"""Observe the stock ARM transparent row, never record original art or write guest memory."""
from hashlib import sha256
from collections import Counter
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR
from oasis81_gdi import Profile, launch, pa


class Rows(Profile):
    def __init__(self,*args,**kw):
        super().__init__(*args,**kw)
        self.cpu.hook_add(UC_HOOK_CODE,self.row81,begin=0xc08e9e08,end=0xc08e9e08)
        self.audit81=Counter()
        self.hash81=[sha256(),sha256(),sha256()]
        self.last81=None

    def row81(self,c,pc,size,ctx):
        if self.stage81!=0x78290:
            return
        dest,src,w,key=(c.reg_read(UC_ARM_REG_R0+i) for i in range(4))
        self.audit81['rows']+=1
        if w!=800 or key>65535 or self.audit81['rows']>480:
            self.audit81['unexpected']+=1
            return
        def read(addr):
            row=bytearray()
            while len(row)<1600:
                n=min(4096-(addr&4095),1600-len(row))
                start=pa(c,addr)
                if start is None or not self.contains_ram(start,n) or pa(c,addr+n-1)!=start+n-1:
                    raise ValueError('unmapped row')
                row.extend(c.mem_read(start,n))
                addr+=n
            return row
        source,prior=read(src),read(dest)
        after=source.copy()
        for i,(s,d) in enumerate(zip(memoryview(source).cast('H'),memoryview(prior).cast('H'))):
            if s==key:
                self.audit81['transparent']+=1
                if d!=key:
                    self.audit81['different']+=1
                    after[2*i:2*i+2]=prior[2*i:2*i+2]
        self.audit81['key_'+hex(key)]+=1
        self.audit81['caller_'+hex(c.reg_read(UC_ARM_REG_LR))]+=1
        if self.last81:
            self.audit81[f'step_{dest-self.last81[0]}_{src-self.last81[1]}']+=1
        self.last81=(dest,src)
        for h,b in zip(self.hash81,(source,prior,after)):
            h.update(b)

    def observe80(self,c,pc,size,ctx):
        active=self.stage81
        super().observe80(c,pc,size,ctx)
        if active==0x78290 and not self.stage81:
            self.log79('rows81',counts=dict(self.audit81),hashes=[h.hexdigest() for h in self.hash81])


if __name__=='__main__':
    launch(Rows,map65=20)
