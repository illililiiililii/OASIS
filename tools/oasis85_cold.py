"""Check OEM My Menu persistence across two independent virtual CE boots.

Only guest sector writes survive. No VM checkpoint, RAM or real device.
"""
from hashlib import sha256
from PIL import Image
import sys
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_LR
from gd13my_arm import instruction
from unittest.mock import patch
from oasis80_menu import Menu, home, phone, DISABLED, EMPTY


def slot(path):
    with Image.open(path) as pic:
        if pic.size!=(800,480):
            raise ValueError('not LCD')
        return sha256(pic.convert('RGB').crop((6,110,328,307)).tobytes()).hexdigest()


MAP = 'a7a4c973f1b22905dbf6a0ab1818a9045616557a90421ec3cd5b8378232739eb'


class Reopen(Menu):
    expected85=DISABLED

    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        # Observe OEM calls like the first launch, but never register again.
        self.slot80=7
        self.last85=None
        self.events85=[]
        def timer(c,pc,size,_):
            if self.sequence65!=1 or size!=4 or instruction(c,0x283f74)!=0x327050:
                return
            lr=c.reg_read(UC_ARM_REG_LR)
            if pc==0xab6f4:
                if c.reg_read(UC_ARM_REG_R2)!=0x2744:
                    return
                label='expiry'
            elif c.reg_read(UC_ARM_REG_R1)!=0x2744:
                return
            elif pc==0x2840f8 and lr==0xa0ddc and c.reg_read(UC_ARM_REG_R2)==5000:
                label='set'
            elif pc==0x2840d8 and lr==0x94154:
                label='kill'
            else:
                return
            self.mark85(label)
        for pc in (0x2840d8,0x2840f8,0xab6f4):
            self.cpu.hook_add(UC_HOOK_CODE,timer,begin=pc,end=pc)
        self.plan=[(20020896,'tap 778 461'),(22020896,'end')]


    def mark85(self,label):
        print('menu85',label,self.clock_ticks(),flush=True)
        self.events85.append(label)

    def save(self,name):
        super().save(name)
        if name!='lcd' or getattr(self,'sequence65',0)!=1:
            return
        folder=self.output.parent
        screen=folder/'lcd.png'
        if not screen.exists():
            return
        digest=slot(screen)
        if self.last85!=digest:
            self.last85=digest
            print('boot85 transition',self.clock_ticks(),digest,flush=True)
        if digest==self.expected85 and 'slot' not in self.events85:
            self.mark85('slot')
            (folder/'persisted.png').write_bytes(screen.read_bytes())
        if digest==MAP and self.events85==['set','slot','expiry','kill']:
            self.mark85('map')
            (folder/'timeout85.txt').write_text(' '.join(self.events85),encoding='ascii')


def main(tag):
    if not __debug__ or not tag.isascii() or not tag.isalnum() or not tag.startswith('cold85'):
        raise ValueError('fresh offline tag')
    run=home.run_card
    def boots(card,out,**kw):
        again=out.with_name(tag+'read')
        again.mkdir(exist_ok=False)
        with patch.object(home,'Home',Menu):
            run(card,out,**kw)
        if (slot(out/'before02.png')!=EMPTY or slot(out/'before08.png')!=DISABLED
                or not card.overlay or card.first_backing_error):
            raise ValueError('incomplete registration')
        clean=type(card)(card.image,first_lba=card.first_lba,writable_lbas=card.writable_lbas)
        clean.initial_sectors=card.initial_sectors.copy()
        lo,hi=card.writable_lbas
        for lba,sector in card.overlay.items():
            if not lo<=lba<hi or len(sector)!=512:
                raise ValueError('invalid COW record')
            clean.initial_sectors[lba]=bytes(sector)
        print('boot85 fresh CE, changed sectors',len(card.overlay),flush=True)
        with patch.object(home,'Home',Reopen):
            run(clean,again,**kw)
        digest=slot(again/'before02.png')
        print('boot85 slot',digest,flush=True)
        if clean.first_backing_error:
            raise ValueError('second boot backing error')
        proof=again/'timeout85.txt'
        if (digest!=MAP or slot(again/'lcd.png')!=MAP or slot(again/'persisted.png')!=DISABLED
                or proof.read_text()!='set slot expiry kill map'):
            raise ValueError('unconfirmed slot or unexpected dismissal')
        print('boot85 persisted through reboot and timed out',flush=True)
    sys.argv[1:]=['--menu80',tag]
    with patch.object(home,'run_card',boots):
        phone.main(audio50='claim56',offline55=tag,map65=38 if tag.startswith('cold85join') else 22)


if __name__=='__main__':
    main(sys.argv[1])
