"""Passive guest-PC sampling of the pinned .061 rear compositor. Offline only."""
from collections import Counter
from struct import unpack
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_SP
from oasis80_producer import Producer, launch, pa


class Profile(Producer):
    layers80 = True
    stage81 = None

    def service_block(self,cpu,address,size,data):
        if self.stage81:
            now=self.clock_units
            self.cost81[address,cpu.reg_read(UC_ARM_REG_LR)]+=now-self.previous81
            self.longest81=max(self.longest81,now-self.previous81)
            self.previous81=now
            self.samples81+=1
        super().service_block(cpu,address,size,data)

    def observe80(self,c,pc,size,ctx):
        before=self.sample80
        super().observe80(c,pc,size,ctx)
        if before==self.sample80:
            return
        if pc in (0x78290,0x790e0):
            sp=c.reg_read(UC_ARM_REG_SP)
            count=28 if pc==0x78290 else 20
            src=pa(c,sp)
            if src is None or pa(c,sp+count-1)!=src+count-1 or not self.contains_ram(src,count):
                raise ValueError('unverified GDI stack')
            self.args81=[c.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
            self.args81+=unpack('<'+'I'*(count//4),c.mem_read(src,count))
            self.cost81=Counter()
            self.samples81=self.longest81=0
            self.begin81=self.previous81=self.clock_units
            self.stage81=pc
        elif self.stage81 and pc in (0x78294,0x79104):
            span=self.clock_units-self.begin81
            end=self.clock_units-self.previous81
            pages=Counter()
            for (addr,lr),units in self.cost81.items():
                pages[addr&~4095]+=units
            self.log79('profile81',entry=hex(self.stage81),exit=hex(pc),units=span,
                       samples=self.samples81,tail=end,longest=max(self.longest81,end),
                       arguments=self.args81,
                       pages=[[hex(k),n] for k,n in pages.most_common()],
                       hotspots=[[hex(k),hex(lr),n] for (k,lr),n in self.cost81.most_common(48)])
            self.stage81=None


if __name__=='__main__':
    launch(Profile,map65=20)
