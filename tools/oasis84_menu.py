"""Offline CE route exercise. Reuse the pinned OEM slot and native map input."""
import sys
from oasis80_menu import Menu, home, phone, Image, sha256
from oasis79_key import pa
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_LR

# Pinned stock controls from guide84a. No coordinates are sent to a real unit.
ACTIVE='788132ec46606bc1281240631e5c83d4c578907f788741c558278a9d089faf16'
STAR='a95f561b16057601570cad5aec780f6f14afb63416b39067ff323c29b027438f'
STEPS84={
    10: ((688,420,792,480),'e96f5f64aa898d4d2de45d9241c3804068aa7efd5ba0e4eef15334fad1d828fa', '733 448',900000),
    11: ((126,220,701,396),'3edac4cb9ccad94e8d322d4e48600ac42b30c6211f9afe3214b3b3bc3796cd68', '463 361',300000),
    12: ((252,420,358,478),'7ac5eaf61cab1080daee6b4c8ba2f2adac27155d5815c91b4b2facbc8bd52240', '303 450',1000000),
    13: ((17,15,92,55),STAR,'53 32',1100000),
    14: ((6,110,328,307),ACTIVE,'89 148',350000),
    15: ((17,15,92,55),STAR,'53 32',1150000),
}


class Guidance84(Menu):
    started84=False
    next84=0

    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        from oasis72_volume import watch_volume
        self.observer84=watch_volume(self)
        self.issued84={}
        self.state84={}
        self.ready84={}
        def observe(cpu,pc,size,sig):
            if not self.started84:
                return
            lr=cpu.reg_read(UC_ARM_REG_LR)
            if pc==0x1918c and not 0x10271c<=lr<=0x102c3c:
                return
            ptr=pa(cpu,pc)
            if not ptr or not self.contains_ram(ptr,12) or cpu.mem_read(ptr,12).hex()!=sig:
                return
            args=[cpu.reg_read(i) for i in (UC_ARM_REG_R1,UC_ARM_REG_R2)]
            if pc==0x1918c and args[0]==9:
                self.state84[self.sequence65]=args[1]
            print('route84',self.sequence65,self.clock_ticks(),hex(pc),hex(lr),
                  [i if i<256 else '-' for i in args],flush=True)
        for pc,sig in ((0x1918c,'f0402de910d04de20340a0e1'),(0x11c2c8,'f0412de914d04de20270a0e1'),
                       (0x11dbfc,'f0472de930c29fe50cd08de0'),(0x2fad0,'30402de90050a0e130309fe5')):
            self.cpu.hook_add(UC_HOOK_CODE,observe,sig,begin=pc,end=pc)

    def submit_input(self,sample,ticks):
        old=self.held_contact
        super().submit_input(sample,ticks)
        if (old is None)!=(self.held_contact is None) and self.sequence65>=13:
            print('contact84',self.sequence65,ticks,'up' if self.held_contact is None else 'down',flush=True)

    def save(self,name):
        super().save(name)
        seq=self.sequence65
        if name=='lcd' and self.started84 and seq in STEPS84 and len(self.plan)==1:
            now=self.clock_ticks()
            area,digest,xy,settle=STEPS84[seq]
            if now-self.issued84.setdefault(seq,now)>=settle and self.plan[0][1]=='end':
                with Image.open(self.output.parent/'lcd.png') as im:
                    # The Start button can be drawn behind a modal confirmation.
                    # Also require the OEM route result header.
                    rgb=im.convert('RGB')
                    if seq==12 and sha256(rgb.crop((139,9,431,55)).tobytes()).hexdigest()!=(
                            '4b18ecd8e86028df9fd98cae585c12ea3f085b1c2d6763613c3f765be5c74caa'):
                        return
                    if (self.held_contact is not None or
                            sha256(rgb.crop(area).tobytes()).hexdigest()!=digest or
                            (seq==14 and self.state84.get(seq)!=2)):
                        self.ready84.pop(seq,None)
                        return
                    if self.ready84.setdefault(seq,now)<now:
                        self.plan.insert(0,(now,'tap '+xy))
        if not self.started84 and self.slot80==7:
            self.started84=True
            # The first two taps are the existing no-route refusal and map return.
            self.plan=self.plan[:2]+[(self.last80+1500000,'tap 655 224'),
                                      (self.last80+30000000,'end')]

    def operator_input(self):
        if (self.started84 and len(self.plan)==1 and self.plan[0][1]=='end'
                and self.clock_ticks()>=self.next84):
            self.next84=self.clock_ticks()+8192
            folder=self.output.parent
            item=folder/f'next{self.sequence65+1:02d}.txt'
            if item.exists() and not (folder/'input').exists():
                words=item.read_text(encoding='ascii').split()
                if words==['end']:
                    self.plan=[(self.clock_ticks(),'end')]
                elif len(words)==2:
                    x,y=map(int,words)
                    if not 0<=x<800 or not 0<=y<480:
                        raise ValueError('outside display')
                    self.plan.insert(0,(self.clock_ticks(),f'tap {x} {y}'))
                else:
                    raise ValueError('LCD taps only')
        super().operator_input()


if __name__=='__main__':
    if (not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isascii() or
            not sys.argv[1].isalnum() or not sys.argv[1].startswith('guide84')):
        raise ValueError('fresh guide84 tag required')
    tag=sys.argv[1]
    home.Home=Guidance84
    sys.argv[1:]=['--menu80',tag]
    phone.main(audio50='claim56',offline55=tag,map65=22)
