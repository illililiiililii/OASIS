"""Offline .061 LCD taps. No phone and no physical storage mounted."""
from oasis75_backup import Backup75, home, phone
import sys


class Route77(Backup75):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        start=(124,107)
        more=[(630,433),(630,244),(630,433)]
        back=(708,32)
        change=(630,370)
        taps=[start,*more,back,back,change,*more,
              start,change,*more,back,(630,433),back,back,back,(720,436)]
        ops=[f'tap {x} {y}' for x,y in taps]+['end']
        self.plan=self.plan[:11]+[(23502815+i*500000,op) for i,op in enumerate(ops)]


def verify(folder, references=None):
    from PIL import Image, ImageChops
    from pathlib import Path
    target=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis77'
    def lcd(index):
        with Image.open(folder/f'before{index:02d}.png') as pic:
            if pic.size!=(800,480):
                raise ValueError('wrong LCD resolution')
            return pic.convert('RGB')
    for i,j in ((13,18),(13,24),(14,17),(14,20),(14,25),(14,28),
                (15,16),(15,26),(15,27),(19,23),(21,22),(13,31)):
        if lcd(i).tobytes()!=lcd(j).tobytes():
            raise ValueError(f'LCD mismatch {i}/{j}')
    for i,j,area in ((13,19,(594,361,699,378)),(15,21,(184,424,358,445))):
        if ImageChops.difference(lcd(i),lcd(j)).getbbox()!=area:
            raise ValueError(f'wrong changed area {i}/{j}')
    if references is None:
        references = (target/'usb.png', target/'bt.png')
    usb, bt = references
    for i,path in ((15,usb),(21,bt)):
        with Image.open(path) as reference:
            if lcd(i).tobytes()!=reference.convert('RGB').tobytes():
                raise ValueError('unexpected route page')


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isalnum():
        raise ValueError('fresh offline tag required')
    tag=sys.argv[1]
    home.Home=Route77
    sys.argv[1:]=['--preview66',tag]
    phone.main(audio50='claim56',offline55=tag,map65=15)
    verify(home.lab.WORK/'astra62'/tag)
