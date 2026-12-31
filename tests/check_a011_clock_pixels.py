"""Attribute seven differences without replacing the strict 1742 screen verdict."""
from hashlib import sha256
import json
import sys
from PIL import Image

from check194_route import ROOT,TAGS
from check174_route import changes
from check_a011_handoff import reference

# Visually identified complete H:MM raster on unaltered 800x480 CE captures.
# No inferred glyphs, OCR tolerance, masking or host time adjustments.
FACES={
    'home':((336,13,418,44),{
        8:'abc567481d5b3be093f54453b4800428bd1a752ec579332449da8cb3fa1bc8fa',
        9:'de32df6ae128ef87470154660c952cb3e7ffef10d3e9acf923f57449eeb428a1',
        10:'822d24af9f4075756a8dcd3afa1ad7329ccaadcd3c64f272a1cd2924367fff2e'}),
    'map':((206,18,265,48),{
        8:'bf0b6e47ac1280c8ce9db4ac18ad42a04da2815558cf648b834af195864a89a5',
        9:'f9c783634319669e93284794241cc155a8eb4d0dee3d0a9b00ecb7e74a7c03e7',
        10:'8744313ce00eda3703af78a639bbfb3126f59c0c24a0d2e1453f250c8dd81e15'})
}
STEPS={'home':'home','map':'map','map-home':'map','menu-contact':'home',
       'visit21-full-map':'map','visit22-home-return':'home','granted':'map'}
BASE='491fe17f087da71d30b9ed5f9461e6dbff7792f68c674d1dd1a7d9167de37c59'


def face(kind,tick,digest):
    # In these recorded boots the observed time starts at 09:00.
    # An unrecognized minute or a clock from another phase fails closed.
    minute=tick//(60*32768)
    if FACES[kind][1].get(minute)!=digest or minute not in FACES[kind][1]:
        raise ValueError('unmatched screen clock')
    return '09:%02d'%minute


def readback(n,receipt,rgb):
    folder=ROOT/(TAGS[64]+n)
    assert folder.resolve(strict=True)==folder
    raw=(folder/'closed89.json').read_bytes()
    assert sha256(raw).hexdigest()==receipt
    clock=json.loads((folder/'clock89.json').read_bytes())
    assert clock['tick_hz']==32768 and not clock['terminal_time_error']
    events=json.loads(raw)['navi']['events']
    assert len(events)==len(rgb)==30 and {e['name'] for e in events}==rgb.keys()
    result={}
    for event in events:
        name=event['name']
        if name not in STEPS:continue
        kind=STEPS[name]
        with Image.open(folder/('nav-'+name+'.png')) as im:
            assert im.size==(800,480) and im.mode=='RGB' and sha256(im.tobytes()).hexdigest()==rgb[name]
            digest=sha256(im.crop(FACES[kind][0]).tobytes()).hexdigest()
            result[name]=dict(tick=event['tick'],time=face(kind,event['tick'],digest))
    assert list(result)==list(STEPS)
    return folder,result


def compare(version):
    if not __debug__ or version not in ('r12','r13','clock2226'):raise ValueError('fixed comparisons')
    n={'r12':'2194','r13':'2224','clock2226':'2226'}[version]
    if version=='clock2226':
        from check_a011_controls import rejected_clock
        version='r13'
        assert rejected_clock(ROOT)==n
    report=reference(version+'-'+n+'-compare')
    assert report['trial']==n and report['reference']=='1742' and report['exact_screen_pass'] is False
    assert report['identical_to_2154']==30 and set(report['actual'])==STEPS.keys()|{'before','back'}
    original=json.loads((ROOT/(TAGS[64]+'1742')/'footer174.json').read_bytes())['checked']['rgb']
    prior,control=readback('1742',BASE,original)
    current,observed=readback(n,report['motion']['receipt'],report['checks']['rgb'])
    for name,kind in STEPS.items():
        file='nav-'+name+'.png'
        with Image.open(prior/file) as a,Image.open(current/file) as b:
            delta=changes(a,b)
            assert json.loads(json.dumps(delta))==report['actual'][name]
            x,y,u,v=delta['box']
            l,t,r,h=FACES[kind][0]
            assert l<=x<u<=r and t<=y<v<=h and control[name]['time']!=observed[name]['time']
    return dict(physical=False,trial=n,reference='1742',exact_screen_pass=False,receipt=report['motion']['receipt'],
                original=control,current=observed,changed=9,clock_differences=7,other=['before','back'])


if __name__=='__main__':
    if sys.argv[1:] not in (['r12'],['r13'],['clock2226']):raise ValueError('one recording required')
    print(json.dumps(compare(sys.argv[1]),indent=2))
