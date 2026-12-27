"""Compare manual return from the full-size map, independently of automatic Home resume."""
import json
from hashlib import sha256
from PIL import Image, ImageChops
from check87_icon import ICON,LOST,BOUNDS
from check87_frames import profile
from check87_entry import ROOT

def screen(folder,stem):
    with Image.open(folder/(stem+'.png')) as p:
        assert p.size==(800,480)
        return p.convert('RGB')

def icon(frame):
    return sha256(frame.crop(BOUNDS).tobytes()).hexdigest()

def compare():
    base=ROOT/'compare87map39'
    home=ROOT/'compare87icon42'
    result={}
    for n in (43,44):
        p=ROOT/('compare87map'+str(n))
        trial=profile(p)
        assert trial['evidence']['mode']==f'map{n}'
        first=screen(p,'map')
        assert first.tobytes()==screen(base,'map').tobytes() and icon(first)==ICON
        delta=ImageChops.difference(screen(base,'back'),screen(p,'back')).getbbox()
        assert delta==BOUNDS and icon(screen(base,'back'))==LOST
        u=(p/'uart.bin').read_bytes()
        counts=[u.count(k) for k in (b'I30_HOME enter',b'I30_HOME leave',b'I30_HOME radio snapshot')]
        assert counts==[2,1,2]
        for name in ('back','later','resumed'):
            assert icon(screen(p,name))==ICON
        assert screen(p,'tapped').tobytes()==screen(home,'tapped').tobytes()
        result[str(n)]=dict(difference=delta,icon_rgb=ICON,enter_leave_radio=counts,
                tap=[142,34],evidence=trial)
    return result

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable checks')
    print(json.dumps(compare(),indent=2))
