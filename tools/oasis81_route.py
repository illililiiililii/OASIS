"""Check media, decoder status and audio endpoint independently on the offline LCD."""
from pathlib import Path
import sys
from PIL import Image, ImageChops
from oasis77_media import Route77, home, phone
from oasis78_route import Route78


def check(folder, fixture):
    ref=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis80'
    def rgb(p):
        with Image.open(p) as pic:
            if pic.size!=(800,480):
                raise ValueError('LCD geometry')
            return pic.convert('RGB')
    def shot(n):
        return rgb(folder/f'before{n:02d}.png')
    def same(a,b):
        if ImageChops.difference(a,b).getbbox():
            raise ValueError('unexpected pixel change')
    if fixture:
        states=('fresh-usb','fixture-unknown','fixture-free','fixture-held','fixture-free')
        for n in range(15,26):
            phase=(n-15)%5
            a,b=shot(n),rgb(ref/(states[phase]+'.png'))
            same(a,shot(15+phase))
            for box in ((0,72,800,404),(520,404,800,480),(0,0,288,72),(620,0,800,72)):
                same(a.crop(box),b.crop(box))
        if len({shot(n).crop((288,0,620,72)).tobytes() for n in range(15,20)})!=3:
            raise ValueError('expected idle, service and DSP')
        same(shot(17),shot(19))
    else:
        for a,b in ((13,18),(13,24),(14,17),(14,20),(14,25),(14,28),
                    (15,16),(15,26),(15,27),(19,23),(21,22),(13,31)):
            same(shot(a),shot(b))
        for n,name in ((15,'fresh-usb'),(21,'fresh-bt')):
            old=rgb(ref/(name+'.png'))
            for box in ((0,72,800,404),(520,404,800,480)):
                same(shot(n).crop(box),old.crop(box))
        diff=ImageChops.difference(shot(15),shot(21)).getbbox()
        if not diff or diff[0]<135 or diff[1]<404 or diff[2]>520 or diff[3]>464:
            raise ValueError('unexpected preference delta')
        print(diff)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isascii() or not sys.argv[1].isalnum():
        raise ValueError('fresh offline tag required')
    tag=sys.argv[1]
    fixture=tag.startswith('fixture')
    home.Home=Route78 if fixture else Route77
    sys.argv[1:]=['--preview66',tag]
    # 28 has the launch guard and real observers, never the event fixture.
    candidate=28 if tag.startswith('guard83') else 26 if fixture else 25
    if tag.startswith('intent83'):
        candidate=30
    phone.main(audio50='claim56',offline55=tag,map65=candidate)
    check(home.lab.WORK/'astra62'/tag,fixture)
