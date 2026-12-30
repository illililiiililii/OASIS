"""Account for a known failed PC54 comparison. Can never produce a pass."""
from hashlib import sha256
import json
from PIL import Image, ImageChops
from check97_route_session import TAG, CARD, ROOT, HEADER, Switch, visible_hint, audit, verify, USB

HOME='b249ee0cadb0b8ab2b9a5c7a1a2ddb12b2059a753641a58e24dcc648b27717b2'


def inspect():
    if not __debug__:
        raise ValueError('assertions required')
    try:
        verify('3')
    except AssertionError as exc:
        assert exc.args==('home',)
    else:
        raise ValueError('prior home failure required')
    previous=audit('1',True,card=True)
    folder=ROOT/(TAG+'3')
    v=json.loads((folder/'closed89.json').read_bytes())
    clock=json.loads((folder/'clock89.json').read_bytes())
    assert clock['discovery'] and not clock['terminal_time_error']
    assert clock['elapsed_utc_ms']==[[1290,1000]]
    assert sha256((folder/'stages64.bin').read_bytes()).hexdigest()==v['stage_sha']
    assert v['renderer']['trial']==CARD[1] and v['renderer']['extra_sectors']==8
    assert visible_hint((folder/'test.serial.log').read_bytes())==[('map_return93',True),('map_return93',False)]
    nav=v['navi']
    assert nav['manual_key'] and not nav['map_button_returned'] and nav['same_session']
    events=nav['events']
    assert len(events)==28 and events[-1]['focus']==[1,2,1]
    assert all(a['tick']<b['tick'] for a,b in zip(events,events[1:]))
    visits=[f'visit{i}-{tag}' for i,(tag,_) in enumerate(Switch.steps[:-1])]
    assert len(visits)==20
    frames={}
    rgb={}
    for e in events:
        key=e['name']
        with Image.open(folder/f'nav-{key}.png') as im:
            assert im.size==(800,480) and im.mode=='RGB'
            frames[key]=im.copy()
        data=frames[key].tobytes()
        assert sha256(HEADER+data).hexdigest()==e['image']
        rgb[key]=sha256(data).hexdigest()
        if key in visits or key=='missing-manual-key':
            assert e['focus']==[1,2] and e['video']==30 and e['parks']==1 and e['returns']==0
    matched=[]
    for key in previous['rgb']:
        dest=key
        if key.startswith('visit'):
            i=int(key.split('-')[0][5:])
            dest=visits[i if i<=8 else i+6]
        if key!='home':
            assert rgb[dest]==previous['rgb'][key],key
            matched.append(dest)
    with Image.open(ROOT/'mtls89renderCard96manual1/nav-home.png') as ref:
        assert sha256(ref.tobytes()).hexdigest()==previous['rgb']['home']
        diff=ImageChops.difference(frames['home'],ref)
    assert rgb['home']==HOME and diff.getbbox()==(25,78,784,447)
    assert sum(any(px) for px in diff.getdata())==102879
    assert rgb[visits[6]]==rgb[visits[16]]==USB
    for i,j in ((5,10),(9,13),(11,12)):
        assert rgb[visits[i]]==rgb[visits[j]]
    regions=[]
    for i,j in ((8,9),(6,11)):
        change=ImageChops.difference(frames[visits[i]],frames[visits[j]])
        assert change.getbbox()==(594,361,699,378)
        regions.append(list(change.getbbox()))
    return dict(passed=False,physical=False,synthetic=True,failure='initial home RGB',
                initial_home_difference=102879,matched_prior_frames=len(matched),
                visited=len(visits),changes=regions,same_session=True,manual_return=True,
                video=v['video'],ack=len(v['ack']),sent=v['audio_sent'],guide=v['guide'],
                clock=clock,images=rgb)


if __name__=='__main__':
    print(json.dumps(inspect(),indent=2))
