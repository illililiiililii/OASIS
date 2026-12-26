"""Compare the ordinary CE viewer's LCD samples with IRQ-boundary witnesses."""
from hashlib import sha256
from PIL import Image
from av9_lcd import camera_number
from oasis75_camera import key_count
from oasis85_front import Front85, SITES, PINS, launch


class Observer85(Front85):
    def __init__(self,*args,**kw):
        super().__init__(*args,**kw)
        if getattr(self,'roundtrip85',False):
            if len(self.plan)!=22 or self.plan[-1][1]!='end':
                raise ValueError('unexpected rear workflow')
            # Leave acquisition and the original release/refresh intact.
            ops=['tap 630 370','tap 630 370','tap 630 433','tap 630 244']*8
            ops+=['tap 708 32']*3+['tap 720 436','end']
            self.plan[-1:]=[(32002815+i*500000,op) for i,op in enumerate(ops)]

    def save(self, name):
        watch = (name=='lcd' and getattr(self,'reverse64',False)
                 and getattr(self,'rows78',None) and self.rear_camera.frames<=12)
        result=super().save(name)
        if not watch:
            return result
        with Image.open(self.output.parent/'lcd.png') as im:
            im=im.convert('RGB')
            if im.size!=(800,480):
                raise ValueError('unexpected viewer size')
            self.log79('viewer85',number=camera_number(im),
                       keys=key_count(self.display,self),
                       rgb=sha256(im.tobytes()).hexdigest())
        return result


if __name__=='__main__':
    from check80_rear_owner import load
    base,image=load()
    SITES[0x78d38]='c12200ebc7d800ea000053e3'
    for site in (0x534e0,0x5350c,0x5351c,0x26c24,0x26c28,0x53520,0x53554):
        PINS[site]=image[site-base:site-base+12].hex()
    import sys
    Observer85.roundtrip85=sys.argv[1].startswith('join85repeat')
    launch(Observer85,map65=38 if sys.argv[1].startswith('join85') else 37)
