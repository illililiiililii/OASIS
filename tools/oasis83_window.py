"""Offline CE sampling across the first camera frame and SetWindowPos."""
from collections import Counter
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R2, UC_ARM_REG_R4, UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_LR
from oasis79_key import pa
from observe_ce_dispatch import owner_token
from oasis79_media import PINS
from oasis81_av import Av81, SITES, launch


class Window83(Av81):
    phase83=None
    done83=False

    def __init__(self,*args,**kw):
        super().__init__(*args,**kw)
        self.lookup83=Counter()
        self.active83={}
        if self.exports83:
            self.cpu.hook_add(UC_HOOK_CODE,self.observe83,begin=0xc007a62c,end=0xc007a62c)
            self.cpu.hook_add(UC_HOOK_CODE,self.observe83,begin=0xc007a668,end=0xc007a668)

        if self.ordinal83:
            for pc in (0xc007a62c,0xc007a688,0xc007a6b8):
                self.cpu.hook_add(UC_HOOK_CODE,self.export83,begin=pc,end=pc)

    def export83(self,c,pc,size,ctx):
        if not self.phase83:
            return
        if pc==0xc007a62c:
            self.lookup83['calls']+=1
            self.active83[owner_token(c)]=self.clock_units
        elif pc==0xc007a688:
            # Successful comparison. Only retain PE table locations and index.
            base=c.reg_read(UC_ARM_REG_R8)
            rva=(c.reg_read(UC_ARM_REG_R9)-base)&0xffffffff
            index=c.reg_read(UC_ARM_REG_R4)
            self.lookup83[f'{base:x}/{rva:x}/{index}']+=1
        else:
            start=self.active83.pop(owner_token(c),None)
            if start is not None:
                self.lookup83['inclusive_units']+=self.clock_units-start
                self.lookup83['returns']+=1

    def observe83(self,c,pc,size,ctx):
        if not self.phase83:
            return
        if pc==0xc007a668:
            self.lookup83['comparisons']+=1
            return
        # Never export arbitrary guest strings. Match ROM export names only.
        ptr=c.reg_read(UC_ARM_REG_R2)
        phys=pa(c,ptr)
        name='?'
        if phys is not None and self.contains_ram(phys,64) and pa(c,ptr+63)==phys+63:
            raw=bytes(c.mem_read(phys,64)).split(b'\\0')[0]
            if raw in self.exports83:
                name=raw.decode('ascii')
        self.lookup83[name]+=1
        self.lookup83['calls']+=1

    def split83(self,phase):
        now=self.clock_units
        if self.phase83:
            self.log79('window83',stage=self.phase83,units=now-self.start83,
                       tail=now-self.last83,samples=self.count83,peak=self.peak83,
                       runs=self.runs83[:64],changes=len(self.runs83),
                       hotspots=[[t,hex(pc),hex(lr),n] for (t,pc,lr),n in self.bins83.most_common(24)],
                       owners=list(self.owners83.items()),lookups=self.lookup83.most_common(20))
            self.lookup83.clear()
            self.active83.clear()
        self.phase83=phase
        self.start83=self.last83=now
        self.count83=self.peak83=0
        self.bins83=Counter()
        self.owners83=Counter()
        self.runs83=[]

    def service_block(self,cpu,address,size,data):
        if not self.done83 and getattr(self,'reverse64',False):
            if not self.phase83 and self.rear_camera.frames:
                self.split83('lead')
            if self.phase83:
                token=owner_token(cpu) or '?'
                delta=self.clock_units-self.last83
                self.last83=self.clock_units
                self.peak83=max(self.peak83,delta)
                self.count83+=1
                self.bins83[token,address,cpu.reg_read(UC_ARM_REG_LR)]+=delta
                self.owners83[token]+=delta
                if not self.runs83 or self.runs83[-1][0]!=token:
                    self.runs83.append([token,self.last83-self.start83])
        super().service_block(cpu,address,size,data)

    def media79(self,c,pc,size,ctx):
        n=self.samples79
        super().media79(c,pc,size,ctx)
        if self.done83 or n==self.samples79:
            return
        if pc==0x26c24:
            self.log79('caller83',owner=owner_token(c))
            self.split83('position')
        elif pc==0x26c28:
            self.split83(None)
            self.done83=True


if __name__=='__main__':
    from check80_rear_owner import load
    base,image=load()
    SITES[0x78d38]='c12200ebc7d800ea000053e3'
    for site in (0x534e0,0x5350c,0x5351c,0x26c24,0x26c28,0x53520,0x53554):
        PINS[site]=image[site-base:site-base+12].hex()
    import sys
    from media17_lab import rom_exports
    from pathlib import Path
    import os
    Window83.ordinal83=sys.argv[-1].startswith('index')
    Window83.exports83={name.encode('ascii') for name in rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS'])) if name.isascii()} if sys.argv[-1].startswith('lookup') else set()
    launch(Window83,map65=27)
