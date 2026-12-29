"""Verify detached DMB layers against both the CE LCD and the saved full-size PNGs."""
from hashlib import sha256
import json

from PIL import Image,ImageChops

from check95_layers import corner_pixels
from check95_operator import receipt,ROOT
from gd13my_display import RGB565


def read(number,name):
    with Image.open(ROOT/f'av95-{number}'/(name+'.png')) as im:
        assert im.mode=='RGB' and im.size==(800,480)
        return im.copy()


def report():
    if not __debug__:
        raise ValueError('validation required')
    panel=receipt('8','h',layers=True)
    reference=receipt('6','f')
    off=receipt('7','g')
    assert reference['panel']['mismatch']==[] and off['panel']['mismatch']==['dmb-current']
    points=corner_pixels()
    assert len(points)==len(set(points))==48
    raw=(ROOT/'av95-8'/'layers.json').read_bytes()
    evidence=json.loads(raw)
    steps={r['step']:r for r in panel['panel']['steps']}
    layers={}
    for name,r in evidence.items():
        im=read(8,name)
        assert r['frame']==steps[name]['frame'] and steps[name]['changes']>0
        pix=[im.getpixel(xy)for xy in points]
        assert r['pixels']==list(map(list,pix))
        foreground=r['graphics']
        under=r['background']
        assert len(foreground)==48 and (under is None or len(under)==48)
        keys=[i for i,k in enumerate(foreground) if k==r['key']]
        assert not keys or under is not None
        source=[under[i] if i in keys else k for i,k in enumerate(foreground)]
        if not r['video_planes']:
            assert [tuple(RGB565[k])for k in source]==pix
        layers[name]=dict(frame=r['frame'],key=r['key'],alpha=r['alpha'],
                          underlay=under is not None,planes=r['video_planes'],
                          keyed=len(keys),foreground_black=foreground.count(0),
                          resolved_black=source.count(0),lcd_black=pix.count((0,0,0)),
                          lcd_matches_foreground=sum(tuple(RGB565[v])==p for v,p in zip(foreground,pix,strict=True)))
        if name.startswith('dmb'):
            for label,n in [('absent',6),('rf_off',7)]:
                sample=read(n,name)
                diff=ImageChops.difference(im,sample)
                delta=diff.crop((0,80,800,480))
                layers[name][label]=dict(full=diff.getbbox(),body=delta.getbbox(),
                    changed=sum(p!=(0,0,0)for p in delta.get_flattened_data()),
                    corner_changes=sum(im.getpixel(p)!=sample.getpixel(p)for p in points))
    shared=evidence['position2']['background']
    assert shared and all(x['background']==shared for x in evidence.values())
    assert all(layers[n]['keyed']==48 and not layers[n]['planes'] for n in ('dmb','dmb-current'))
    assert layers['position2']['keyed']==36 and layers['position2']['lcd_matches_foreground']==12
    assert layers['dmb-current']['rf_off']['changed']==layers['dmb-current']['rf_off']['corner_changes']==48
    assert not panel['panel']['mismatch']
    return dict(shared_background_pixels=len(shared),evidence=sha256(raw).hexdigest(),phone=False,profile='PC52 bt-media95',
                prepare_s=panel['prepare_s'],ready_s=panel['panel']['ready_s'],
                mismatch=panel['panel']['mismatch'],layers=layers)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
