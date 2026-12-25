"""Offline CE. Compare DSP and SW publisher cycles with the same audio states."""
from oasis78_route import Route78,home,phone
from hashlib import sha256
from pathlib import Path
from PIL import Image
import sys


def verify(folder):
    root=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis81'
    def rgb(p):
        with Image.open(p) as image:
            if image.size!=(800,480):
                raise ValueError('geometry')
            return image.convert('RGB')
    previous=('usb','service','free','held','free')
    titles=set()
    for i in range(11):
        pic=rgb(folder/f'before{i+15}.png')
        ref=rgb(root/(previous[i%5]+'.png'))
        if 7<=i<=9:
            titles.add(pic.crop((288,0,620,72)).tobytes())
            if pic.tobytes()==ref.tobytes():
                raise ValueError('stale DSP label')
            pic.paste(ref.crop((288,0,620,72)),(288,0))
        if pic.tobytes()!=ref.tobytes():
            raise ValueError(f'changed audio or media pixels at {i}')
    if len(titles)!=1 or sha256(next(iter(titles))).hexdigest()!=\
            '5a07b0dc06fc08634fc719a27f03b899487d841b5ecacc4914aaddcf1cac407e':
        raise ValueError('unstable SW header')


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isascii() or not sys.argv[1].isalnum():
        raise ValueError('new offline tag')
    tag=sys.argv[1]
    home.Home=Route78
    sys.argv[1:]=['--preview66',tag]
    phone.main(audio50='claim56',offline55=tag,map65=29)
    verify(home.lab.WORK/'astra62'/tag)
