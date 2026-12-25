"""Offline route preference and last-publisher regression, not a live AA session."""
from pathlib import Path
import sys
from oasis77_media import Route77, home, phone, verify


def check(folder, *, refresh=False):
    root = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration'
    previous = root/'oasis78/idle.png', root/'oasis80/bt.png'
    if not refresh:
        return verify(folder, previous)
    from PIL import Image, ImageChops
    verify(folder, (root/'oasis80/fresh-usb.png', root/'oasis80/fresh-bt.png'))
    for i, ref in zip((15,21),previous):
        with Image.open(folder/f'before{i}.png') as current, Image.open(ref) as prior:
            diff=ImageChops.difference(current.convert('RGB'),prior.convert('RGB'))
            if (diff.getbbox()!=(349,27,738,445) or diff.crop((0,60,800,404)).getbbox()
                    or diff.crop((0,404,510,480)).getbbox()):
                raise ValueError('unexpected changes outside status and header')


if __name__ == '__main__':
    refresh=sys.argv[1:2]==['--refresh']
    if refresh:
        del sys.argv[1]
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isascii() or not sys.argv[1].isalnum():
        raise ValueError('fresh offline tag required')
    tag=sys.argv[1]
    home.Home=Route77
    sys.argv[1:]=['--preview66',tag]
    phone.main(audio50='claim56',offline55=tag,map65=23 if refresh else 22)
    check(home.lab.WORK/'astra62'/tag,refresh=refresh)
