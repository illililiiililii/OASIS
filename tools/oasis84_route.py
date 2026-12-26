"""Offline .061 media page with production observer or isolated two-cycle fixture."""
from pathlib import Path
import sys
from PIL import Image, ImageChops
from oasis78_route import Route78, home, phone
from oasis77_media import Route77


def check(folder, fixture):
    root=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration'
    def rgb(p):
        with Image.open(p) as pic:
            if pic.size!=(800,480):
                raise ValueError('LCD size')
            return pic.convert('RGB')
    def shot(i):
        return rgb(folder/f'before{i:02d}.png')
    def same(a,b,label):
        box=ImageChops.difference(a,b).getbbox()
        if box:
            raise ValueError((label,box))
    if not fixture:
        for a,b in ((13,18),(13,24),(14,17),(14,20),(14,25),(14,28),
                    (15,16),(15,26),(15,27),(19,23),(21,22),(13,31)):
            same(shot(a),shot(b),(a,b))
        delta=ImageChops.difference(shot(15),shot(21)).getbbox()
        if not delta or not (529<=delta[0]<delta[2]<=764 and 340<=delta[1]<delta[3]<=400):
            raise ValueError(('preference',delta))
        print('setting',delta)
        states={15:'usb',21:'bt'}
    else:
        states=dict(enumerate(['usb','service','free','held','free','usb','service',
                               'sw','sw','sw','usb'],15))
    for n,state in states.items():
        a=shot(n)
        prev=rgb(root/'oasis81'/((('held' if n==23 else 'free') if state=='sw' else state)+'.png'))
        title=rgb(root/'oasis82/sw.png') if state=='sw' else prev
        same(a.crop((0,0,800,148)),title.crop((0,0,800,148)),('header',n))
        same(a.crop((520,404,800,480)),prev.crop((520,404,800,480)),('device',n))
        same(a.crop((0,212,800,340)),prev.crop((0,276,800,404)),('actions',n))
        same(a.crop((529,148,764,208)),prev.crop((529,212,764,272)),('playback',n))
        same(a.crop((0,148,800,340)),shot(15).crop((0,148,800,340)),('snapshot',n))
        if fixture:
            same(a.crop((0,340,800,404)),shot(15).crop((0,340,800,404)),('music',n))
    print('verified',sorted(states))


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isascii() or not sys.argv[1].isalnum():
        raise ValueError('fresh offline tag')
    tag=sys.argv[1]
    fixture=tag.startswith('states84')
    guard=tag.startswith('guard84')
    bt=tag.startswith('bt85')
    media=bt or tag.startswith('media85')
    if not fixture and not guard and not media and not tag.startswith('route84'):
        raise ValueError('route84, guard84, media85, bt85 or states84')
    home.Home=Route78 if fixture else Route77
    sys.argv[1:]=['--preview66',tag]
    phone.main(audio50='claim56',offline55=tag,map65=32 if fixture else 33 if guard else 35 if bt else 34 if media else 31)
    check(home.lab.WORK/'astra62'/tag,fixture)
