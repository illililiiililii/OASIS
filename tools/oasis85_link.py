"""PC36/37: navigate to the existing setting, change and restore via stock taps."""
import sys
from PIL import Image, ImageChops
from oasis77_media import Route77, home, phone


class Links85(Route77):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        for i in (15,21):
            self.plan[i]=(self.plan[i][0],'tap 630 370')
        self.plan[16]=(self.plan[16][0],'tap 124 107')


def check(folder):
    def shot(i):
        with Image.open(folder/f'before{i:02d}.png') as im:
            if im.size!=(800,480):
                raise ValueError('wrong size')
            return im.convert('RGB')
    for a,b in ((15,16),(13,17),(13,18),(21,22),(19,23),(13,24),(15,26),(15,27),(13,31)):
        if shot(a).tobytes()!=shot(b).tobytes():
            raise ValueError(('page',a,b))
    for a,b in ((13,19),(15,21)):
        box=ImageChops.difference(shot(a),shot(b)).getbbox()
        if not box or not (529<=box[0]<box[2]<=764 and 340<=box[1]<box[3]<=400):
            raise ValueError(('music preference',a,b,box))
        print('links85',a,b,box)


if __name__=='__main__':
    tag=sys.argv[1]
    if not __debug__ or not tag.startswith('link85') or not tag.isascii() or not tag.isalnum():
        raise ValueError('use a fresh link85 tag')
    home.Home=Links85
    sys.argv[1:]=['--preview66',tag]
    profile = 39 if tag.startswith('link85post86') else (37 if tag.startswith('link85guard') else 36)
    if tag.startswith('link85expose87'):
        profile=42
    phone.main(audio50='claim56',offline55=tag,map65=profile)
    check(home.lab.WORK/'astra62'/tag)
