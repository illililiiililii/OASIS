"""Correlate PC50 serial events and the pixels actually visible at each step."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from PIL import Image, ImageChops
from check92_panel import STEPS, HEADER, view, EVENTS

ROOT=Path(__file__).resolve().parents[2]/'Workspace/astra92'


def read_image(path):
    with Image.open(path) as image:
        assert image.size==(800,480)
        return image.convert('RGB')


def audit(number):
    if not __debug__ or not number.isascii() or not number.isdecimal():
        raise ValueError('isolated PC50 number required')
    folder=ROOT/('panel'+number)
    raw=(folder/'results.json').read_bytes()
    data=json.loads(raw)
    assert data['events']==[v.decode() for v in EVENTS]
    images=[]
    for i,(row,name) in enumerate(zip(data['runs'],STEPS,strict=True)):
        assert row['name']==name
        picture=read_image(folder/f'{i}-{name}.png')
        images.append(picture)
        frame=HEADER+picture.tobytes()
        assert sha256(frame).hexdigest()==row['sha256']
        row['visible']=view(frame)
        if name=='menu':
            assert len([k for k,_,_ in row['events'] if k==0])==1
        if number!='1':
            assert row['visible']==name and row['first'][0]<=row['target'][0]<=row['elapsed_s']*1000+.1
            if i:
                assert row['consumed'][0]<=row['uart_empty'][0]<=row['target'][0]
                assert row['uart_queued']>0 and row['uart_before']==0
    data['source']=sha256(raw).hexdigest()
    data['panel']=int(number)
    if number=='1':
        # Historical observation only. The next control was sent after 9 s.
        # The first menu command was accepted but still displayed the radio.
        assert [r['visible'] for r in data['runs']]==['home','radio','radio','position','radio','menu','position']
        diff=ImageChops.difference(*images[1:3])
        assert diff.getbbox()==(321,16,323,17)
        assert all(any(diff.getpixel((x,16))) for x in (321,322))
        data['failed_menu']=dict(step=2,pixels=2,bounds=diff.getbbox())
    return data


if __name__=='__main__':
    print(json.dumps(audit(*sys.argv[1:]),indent=2,allow_nan=False))
