"""Check the two failed startup trials without converting a late Home to success."""
from hashlib import sha256
from pathlib import Path
import json
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[2]/'Workspace/astra62'
HEADER = b'P6\n800 480\n255\n'
ORDER = ['open-fm','station','navi-map','full-map','return-home','station-restored']


def case(mode):
    path = ROOT/('alone89mapTime90'+mode)
    assert path.resolve() == path
    data = json.loads((path/'time90.json').read_bytes())
    report = json.loads((path/'panel89.json').read_bytes())
    assert mode in ('Fast','Python','Dispatch')
    assert data['optimized'] == (mode in ('Fast','Dispatch'))
    assert report['stop'] == 'guest_stopped' and not report['failed'] and report['phase']=='end'
    assert not any(report[k] for k in ('physical','phone','marker','assisted'))
    assert report['settings']['size'] == 8118 and not report['settings']['different']
    assert report['settings']['before'] == report['settings']['after']
    assert report['late'] and report['late']-report['ready'] >= 16*32768
    assert [e['name'] for e in report['events']] == ORDER
    images = {}
    for e, t in zip(report['events'],data['timeline'],strict=True):
        assert (e['name'],e['tick']) == (t['name'],t['tick'])
        with Image.open(path/(e['name']+'.png')) as p:
            assert p.size == (800,480)
            im = p.convert('RGB')
            assert sha256(HEADER+im.tobytes()).hexdigest() == e['image']
            images[e['name']] = im
    data.update(profile=report['proof'],settings=report['settings']['after'],
                first_home_delay_ticks=report['events'][0]['tick']-report['ready'],
                verdict='FAIL late initial Home',tag=report['tag'])
    return data, images


def compare(before='Python', after='Fast'):
    if not __debug__ or (before,after) not in (('Python','Fast'),('Fast','Dispatch')):
        raise ValueError('assertions required')
    old,a = case(before)
    new,b = case(after)
    assert old['profile'] == new['profile'] and old['settings'] == new['settings']
    diff = {}
    for k in ORDER:
        rgb = ImageChops.difference(a[k],b[k])
        diff[k] = dict(box=rgb.getbbox(),pixels=sum(pixel!=(0,0,0) for pixel in rgb.getdata()))
    return {before:old,after:new,'differences':diff}


if __name__ == '__main__':
    print(json.dumps(compare(),indent=2))
