"""Exercise manual refresh using offline CE events only, never a phone/vehicle."""
from oasis77_media import Route77, home, phone
import sys


class Route78(Route77):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        ops=['tap 630 433']*10+['tap 708 32']*3+['tap 720 436','end']
        self.plan=self.plan[:14]+[(23502815+(i+3)*500000,op) for i,op in enumerate(ops)]


def verify(folder):
    from PIL import Image,ImageChops
    def capture(index):
        with Image.open(folder/f'before{index:02d}.png') as pic:
            if pic.size!=(800,480):raise ValueError('unexpected LCD')
            return pic.convert('RGB')
    states=[capture(i) for i in range(15,26)]
    for i,img in enumerate(states):
        if img.tobytes()!=states[i%5].tobytes():raise ValueError('cycles differ')
        bounds=ImageChops.difference(states[0],img).getbbox()
        if not i%5:
            if bounds:raise ValueError('stale')
        elif not bounds or bounds[0]<450 or bounds[1]<404 or bounds[3]>464:
            raise ValueError(f'wrong delta {i} {bounds}')
    if len(set(img.tobytes() for img in states))!=4 or states[2].tobytes()!=states[4].tobytes():
        raise ValueError('incorrect number of states or stale Wave')


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isalnum():
        raise ValueError('fresh offline tag required')
    tag=sys.argv[1]
    home.Home=Route78
    sys.argv[1:]=['--preview66',tag]
    phone.main(audio50='claim56',offline55=tag,map65=17)
    verify(home.lab.WORK/'astra62'/tag)
