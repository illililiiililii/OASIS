"""Verify PC53 live fields independently of menu recognition and UI return."""
from hashlib import sha256
import json
import sys
from PIL import Image,ImageChops
from check89_live import ROOT
from check89_navikey import HEADER,CLOCK,ENTRY,map_match
from check93_manual import visible_hint
from check93_manual_report import BACK
from check93_status_report import ABSENT
from check96_route_session import Route,PROFILE,CARD

USB='1f17b9ff91e7a070249f1e91dca06a5272848b01f31d80c1449917eb6b950dbe'


def audit(n,manual,*,card=False):
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('numbered captures required')
    if card and not manual:
        raise ValueError('PC54 checks use the independent manual route')
    profile=CARD if card else PROFILE
    folder=ROOT/(('mtls89renderCard96' if card else 'mtls89renderRoute96')+('manual' if manual else 'x')+n)
    data=json.loads((folder/'closed89.json').read_bytes())
    log=(folder/'test.serial.log').read_bytes()
    assert data['renderer']['trial']==profile[1] and data['renderer']['extra_sectors']==8
    assert data['kind']=='retire' and data['tls'] and data['stop']=='guest_stopped'
    assert data['audio_sent']==66 and data['guide']==12
    nav=data['navi']
    assert nav['same_session'] and nav['status_visits']==len(Route.steps)-1
    visits=['visit%d-%s'%(i,t) for i,(t,_) in enumerate(Route.steps[:-1])]
    tail=['missing-manual-key','granted','back'] if manual else ['incomplete-return']
    events=nav['events']
    assert [e['name'] for e in events]==['home','before','map','map-home','menu-contact',*visits,*tail]
    frames={}
    rgb={}
    for e in events:
        name=e['name']
        with Image.open(folder/('nav-'+name+'.png')) as im:
            assert im.mode=='RGB' and im.size==(800,480)
            frames[name]=im.copy()
            raw=im.tobytes()
        assert sha256(HEADER+raw).hexdigest()==e['image']
        rgb[name]=sha256(raw).hexdigest()
        if name in visits or name==tail[0]:
            assert e['focus']==[1,2] and e['parks']==1 and e['returns']==0 and e['video']==30
    for indices in ((3,13),(4,8,12),(5,9,11),(6,7,10)):
        assert len({rgb[visits[i]] for i in indices})==1
    assert rgb[visits[6]]==USB
    assert rgb[tail[0]]==ABSENT and not map_match(frames[tail[0]],frames['map'])
    diff=ImageChops.difference(frames[tail[0]],frames['map'])
    diff.paste((0,0,0),CLOCK)
    assert diff.getbbox()==ENTRY and sum(any(p) for p in diff.getdata())==4104
    assert data['video']==len(data['ack'])==(42 if manual else 30)
    if manual:
        assert nav['phase']=='end' and nav['returned'] and nav['manual_key'] and not nav['map_button_returned']
        assert data['frames']==42 and data['restart'] and data['ack'][30]['keyframe']
        assert data['goodbye'] and data['exit_seen'] and rgb['back']==BACK
        assert visible_hint(log)==[('map_return93',True),('map_return93',False)]
        assert nav['counts']==[2,2,1,1,3,[0]*8,[1,2,1]]
        assert events[-3]['tick']<events[-2]['tick']<events[-1]['tick']
        assert events[-1]['video']==42 and events[-1]['focus']==[1,2,1]
        assert events[-1]['parks']==events[-1]['returns']==1
    else:
        assert nav['phase']=='settings' and not nav['returned'] and not data['exit_seen']
        assert events[-1]['tick']-events[-2]['tick']>=18*32768
    if card:
        old=audit('1',True)
        assert set(old['rgb'])==set(rgb)
        for name in rgb:
            if name!='menu-contact':
                assert old['rgb'][name]==rgb[name],name
        with Image.open(ROOT/'mtls89renderRoute96manual1/nav-menu-contact.png') as prior:
            diff=ImageChops.difference(frames['menu-contact'],prior.convert('RGB'))
        x0,y0,x1,y1=diff.getbbox()
        assert 440<x0<x1<760 and 165<y0<y1<224
        assert sum(any(p) for p in diff.getdata())>100
    return dict(profile=54 if card else 53,physical=False,peer='synthetic',manual=manual,renderer=profile[1],
                map_button=False,missing_pixels=4104,visits=len(visits),same_session=True,
                usb_music_label=True,output_held=False,video=data['video'],audio=66,guide=12,
                returned=nav['returned'],goodbye=data['goodbye'],rgb=rgb)


if __name__=='__main__':
    mode,n=sys.argv[1:]
    assert mode in ('manual','normal','card')
    print(json.dumps(audit(n,mode!='normal',card=mode=='card'),indent=2))
