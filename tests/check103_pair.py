"""Compare first actionable and fully drawn Home frames in completed CE sessions."""
from hashlib import sha256
import json
from PIL import Image, ImageChops
from check100_return import inspect
from check100_trace import TAG, ROOT
from check103_panel import TAG as PANEL_TAG
from check89_navikey import HEADER, BUTTON


def one(tag,log,n,*,panel):
    folder=ROOT/(tag+n)
    raw=(ROOT.parent/'astra92'/(log+'.out')).read_bytes().splitlines()
    rows=[r.split() for r in raw]
    t0,=[int(f[1]) for f in rows if f[:1]==[b'first100']]
    t1,=[int(f[1]) for f in rows if f[:1]==[b'paint100']]
    enter=next(int(f[1]) for f in rows if f[:1]==[b'route89'] and f[2]==b'(1,')
    assert enter<=t0<=t1
    proof=inspect(n,panel=panel)
    data=json.loads((folder/'closed89.json').read_bytes())
    home=data['navi']['events'][0]
    assert home['name']=='home' and home['tick']==t1
    with Image.open(folder/'first-home100.png') as a, Image.open(folder/'nav-home.png') as b:
        assert a.mode==b.mode=='RGB' and a.size==b.size==(800,480)
        assert a.crop(BUTTON)==b.crop(BUTTON)
        assert sha256(HEADER+b.tobytes()).hexdigest()==home['image']
        assert sha256(a.tobytes()).hexdigest()==proof['first']
        assert sha256(b.tobytes()).hexdigest()==proof['complete']
        changed=sum(any(pixel) for pixel in ImageChops.difference(a,b).get_flattened_data())
    return dict(enter=enter,actionable=t0,complete=t1,gap=t1-t0,enter_to_complete=t1-enter,
                changed=changed,screen=home['image'],session=proof)


def compare():
    if not __debug__:
        raise ValueError('enable all checks')
    control=one(TAG,'trace100ce3','3',panel=False)
    candidate=one(PANEL_TAG,'panel103ce1','1',panel=True)
    assert control['gap']==19400 and control['changed']==29671
    assert control['screen']==candidate['screen']
    assert candidate['gap']==candidate['changed']==0
    assert candidate['session']['first']==control['session']['complete']
    return dict(physical=False,synthetic=True,tick_hz=32768,pc56=control,pc57=candidate)


if __name__=='__main__':
    print(json.dumps(compare(),indent=2))
