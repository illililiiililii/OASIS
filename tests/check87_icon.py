"""A/B the exact CE RGB taps, independent of camera acquisition success."""
from hashlib import sha256
import json
from PIL import Image, ImageChops

from check87_live import ROOT
from check87_frames import profile

ICON='9709af28e881c4d8a2b22d1ac399f33d03a0d3bdb74d85f615db841fbd0ba4af'
LOST='d162488731fe275afde41c41c77d45902461fc0680c55d2cc917f82447c35545'
BOUNDS=(104,7,180,61)


def trial():
    folders=[ROOT/('compare87icon'+code) for code in ('41','42')]
    evidence={p.name:profile(p) for p in folders}
    for p in folders:
        u=(p/'uart.bin').read_bytes()
        counts=[u.count(k) for k in (b'I30_HOME enter',b'I30_HOME leave',b'I30_HOME radio snapshot')]
        assert counts==[3,2,3]
        evidence[p.name]['enter_leave_radio']=counts
        assert evidence[p.name]['evidence']['mode']==p.name[-6:]
    def pixels(p,key):
        with Image.open(p/(key+'.png')) as img:
            assert img.size==(800,480)
            return img.convert('RGB')
    def icon(img):
        return sha256(img.crop(BOUNDS).tobytes()).hexdigest()
    assert icon(pixels(ROOT/'compare87map39','map'))==ICON
    changes={}
    for key in ('map','recover1','recover2','recover3','back','later','resumed','tapped'):
        a,b=(pixels(p,key) for p in folders)
        delta=ImageChops.difference(a,b)
        box=delta.getbbox()
        if key in ('map','recover1','tapped'):
            assert box is None
            if key=='recover1':
                assert icon(b)==ICON
        else:
            assert box==BOUNDS and icon(a)==LOST and icon(b)==ICON
        changes[key]=box
    return dict(evidence=evidence,changes=changes,entry_icon_rgb=ICON,tap=[142,34])


if __name__=='__main__':
    if not __debug__:
        raise ValueError('require assertions')
    print(json.dumps(trial(),indent=2))
