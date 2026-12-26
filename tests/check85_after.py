"""Independent page/setting proof after camera, never overrides camera verdict."""
from pathlib import Path
import sys
from PIL import Image, ImageChops


def check(root):
    ref=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis85'
    def shot(i):
        with Image.open(root/f'before{i:02d}.png') as im:
            if im.size!=(800,480):
                raise ValueError('wrong geometry')
            return im.convert('RGB')
    def same(i,test):
        if shot(i).tobytes()!=test.tobytes():
            raise ValueError(('LCD mismatch',i))
    with Image.open(ref/'usb-route.png') as a, Image.open(ref/'bt-route.png') as b:
        profiles=[a.convert('RGB'),b.convert('RGB')]
    same(15,profiles[0])
    same(21,profiles[0])
    usb=shot(13)
    bt=shot(24)
    if ImageChops.difference(usb,bt).getbbox()!=(594,361,699,378):
        raise ValueError('unexpected change in native settings')
    for n in range(8):
        i=22+4*n
        same(i,profiles[n%2])
        same(i+1,bt if n%2 else usb)
        same(i+2,usb if n%2 else bt)
        same(i+3,shot(14))
        same(i+4,profiles[(n+1)%2])
    same(55,shot(14))
    same(56,usb)
    print('8 post-camera output changes and restoration verified')


if __name__=='__main__':
    check(Path(sys.argv[1]))
