"""Observe copy progress on an unmodified dispatch84 schedule. PC guest only."""
from hashlib import sha256
from oasis79_key import pa
from oasis84_dispatch import Dispatch84, SITES, PINS, launch
from unicorn.arm_const import UC_ARM_REG_R6, UC_ARM_REG_PC


class Front85(Dispatch84):
    src85=None

    def write79(self,c,kind,addr,size,value,ctx):
        prior=len(self.seen)
        super().write79(c,kind,addr,size,value,ctx)
        if (len(self.seen)!=prior and size==8
                and c.reg_read(UC_ARM_REG_PC) in (0xc08ea168,0xc08ea16c)):
            # Source at row 4 + 128 bytes. Confirm the offset at this build's DDI tap.
            if not any((value >> shift) & 0xffff == 0xf818 for shift in range(0,64,16)):
                self.log79('prior85',row=ctx[0])
                return
            if ctx[0]!=4:
                if self.src85:
                    self.log79('during85',row=ctx[0],src=self.source85())
                return
            base=c.reg_read(UC_ARM_REG_R6)-64-4*1600-128
            if base%4096 or (addr&4095)!=((4*3200+160)&4095):
                raise ValueError('unexpected DDI tap')
            pages=[]
            for i in range(0,768000,4096):
                n=min(4096,768000-i)
                phys=pa(c,base+i)
                if (not phys or not self.contains_ram(phys,n)
                        or pa(c,base+i+n-1)!=phys+n-1):
                    raise ValueError('unverified source mapping')
                pages.append((phys,n))
            self.src85=pages
            self.log79('copy85',src=self.source85(),pages=len(pages))

    def source85(self):
        if self.src85:
            return sha256(b''.join(self.cpu.mem_read(p,n) for p,n in self.src85)).hexdigest()

    def add78(self,event,**data):
        super().add78(event,**data)
        if event!='camera75' or data['seq']>8:
            return
        if tuple(data['primary'])!=(0x84000000,800,480,3200,1534400):
            raise ValueError('unverified primary')
        image=self.cpu.mem_read(0x84000000,1534400)
        blob=b''.join(image[i:i+1600] for i in range(0,len(image),3200))
        used=len(blob.rstrip(b'\x00'))
        self.log79('front85',seq=data['seq'],edge=data['edge'],used=used,
                   sha=sha256(blob).hexdigest(),src=self.source85())


if __name__=='__main__':
    from check80_rear_owner import load
    base,image=load()
    SITES[0x78d38]='c12200ebc7d800ea000053e3'
    for site in (0x534e0,0x5350c,0x5351c,0x26c24,0x26c28,0x53520,0x53554):
        PINS[site]=image[site-base:site-base+12].hex()
    launch(Front85,map65=27)
