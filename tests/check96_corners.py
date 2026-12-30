"""Locate changes against the previous verified RF-off DMB scanout."""
import json
from PIL import ImageChops
from check95_layer_report import read,RGB565
from check96_operator import compare,ROOT,corner_pixels


def analyze():
    if not __debug__:
        raise ValueError('verified checks only')
    report=compare('9','i','10','j')
    old=json.loads((ROOT/'av95-8'/'layers.json').read_bytes())
    new=json.loads((ROOT/'av95-10'/'planes96.json').read_bytes())
    points=corner_pixels()
    assert len(set(points))==48
    extra={}
    for name in ('dmb','dmb-current'):
        controls=[]
        for n,ref in ((8,old[name]),(10,new[name])):
            im=read(n,name)
            assert ref['native_equals_reference']
            assert ref['pixels']==[list(im.getpixel(p))for p in points]
            if not ref['video_planes']:
                for i,pixel in enumerate(ref['graphics']):
                    source=ref['background'][i] if pixel==ref['key'] else pixel
                    assert list(RGB565[source])==ref['pixels'][i]
            controls.append(dict(key=ref['key'],planes=ref['video_planes'],
                    fg_black=ref['graphics'].count(0),keyed=ref['graphics'].count(ref['key']),
                    background_black=None if ref['background'] is None else ref['background'].count(0),
                    actual_black=ref['pixels'].count([0,0,0])))
        diff=ImageChops.difference(read(8,name),read(10,name))
        below=diff.crop((0,80,800,480))
        extra[name]=dict(controls=controls,same_background=old[name]['background']==new[name]['background'],
                     all_bounds=diff.getbbox(),body_bounds=below.getbbox(),
                     changed=sum(p!=(0,0,0)for p in below.get_flattened_data()),
                     corners=sum(diff.getpixel(pos)!=(0,0,0) for pos in points))
    return dict(**report,corners=extra)


if __name__=='__main__':
    print(json.dumps(analyze(),allow_nan=False,indent=2))
