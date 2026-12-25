"""Manual or passive refresh using offline CE events only, never a phone/vehicle."""
from oasis77_media import Route77, home, phone
import sys


class Route78(Route77):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        ops=['tap 630 433']*10+['tap 708 32']*3+['tap 720 436','end']
        self.plan=self.plan[:14]+[(23502815+(i+3)*500000,op) for i,op in enumerate(ops)]


def verify(folder, *, update=False):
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

    if update:
        from pathlib import Path
        root=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis80'
        names=('fresh-usb','fixture-unknown','fixture-free','fixture-held','fixture-free')
        for i,state in enumerate(states):
            with Image.open(root/(names[i%5]+'.png')) as sample:
                if sample.size!=(800,480) or state.tobytes()!=sample.convert('RGB').tobytes():
                    raise ValueError(f'wrong observed state at {i}')


if __name__=='__main__':
    update=sys.argv[1:2]==['--refresh']
    if update:
        del sys.argv[1]
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isalnum():
        raise ValueError('fresh offline tag required')
    tag=sys.argv[1]
    home.Home=Route78
    sys.argv[1:]=['--preview66',tag]
    phone.main(audio50='claim56',offline55=tag,map65=24 if update else 17)
    verify(home.lab.WORK/'astra62'/tag, update=update)
