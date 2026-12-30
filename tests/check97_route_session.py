"""Volatile PC54 only. Change the next music choice during a parked USB session."""
from hashlib import sha256
import json
import sys
from unittest.mock import patch
from PIL import Image, ImageChops

from check96_route_session import CARD, ManualRoute, Route, LAST, main, renderer
from check96_route_report import ROOT, HEADER, USB, audit, visible_hint


# Reuse all PC54 contacts. At the existing shortcut, change the preference
# and revisit the connection page, then put it back before manual return.
PICK = (646,370)
TAG = 'mtls89renderCard96manualPref97'


class Switch(ManualRoute):
    steps = Route.steps[:8] + (('start',PICK), ('start',LAST), ('connection',(620,240)),
                              ('media',(655,436)), ('media',(636,370)), ('start',PICK)) + Route.steps[8:]


def verify(n,*,next_connection=False):
    if next_connection:
        from check96_route_session import NEXT as candidate, NEXT_TAG as prefix
    else:
        prefix,candidate = TAG,CARD
    previous = audit('1', True, card=True)
    folder = ROOT/(prefix+n)
    v = json.loads((folder/'closed89.json').read_bytes())
    assert v['renderer']['trial']==candidate[1] and v['renderer']['extra_sectors']==8
    assert v['kind']=='retire' and v['stop']=='guest_stopped' and v['tls']
    assert v['guide']==12 and v['audio_sent']==66 and v['video']==v['frames']==len(v['ack'])==42
    assert v['restart'] and v['ack'][30]['keyframe'] and v['exit_seen'] and v['goodbye']
    nav = v['navi']
    assert nav['same_session'] and nav['phase']=='end' and nav['returned'] and nav['manual_key']
    assert not nav['map_button_returned'] and nav['status_visits']==len(Switch.steps)-1
    assert nav['counts']==[2,2,1,1,3,[0]*8,[1,2,1]]
    assert visible_hint((folder/'test.serial.log').read_bytes())==[('map_return93',True),('map_return93',False)]
    visits = [f'visit{i}-{tag}' for i,(tag,_) in enumerate(Switch.steps[:-1])]
    tail = ['missing-manual-key','granted','back']
    names = ['home','before','map','map-home','menu-contact',*visits,*tail]
    events = nav['events']
    assert [e['name'] for e in events]==names and events[-1]['focus']==[1,2,1]
    images, rgb = {}, {}
    for name,e in zip(names, events, strict=True):
        with Image.open(folder/f'nav-{name}.png') as im:
            assert im.mode=='RGB' and im.size==(800,480)
            images[name]=im.copy()
            pixels=im.tobytes()
        assert sha256(HEADER+pixels).hexdigest()==e['image']
        rgb[name]=sha256(pixels).hexdigest()
        if name in visits or name==tail[0]:
            assert e['focus']==[1,2] and e['video']==30 and e['parks']==1 and e['returns']==0
        if name not in visits:
            assert rgb[name]==previous['rgb'][name],name
    for i,name in enumerate(visits):
        if 9<=i<=13:
            continue
        old = i if i<=8 else i-6
        assert rgb[name]==previous['rgb'][f'visit{old}-{Switch.steps[i][0]}'], name
    assert rgb[visits[10]]==rgb[visits[5]]
    assert rgb[visits[9]]==rgb[visits[13]] and rgb[visits[11]]==rgb[visits[12]]
    assert rgb[visits[6]]==rgb[visits[16]]==USB
    regions=[]
    for a,b in ((8,9),(6,11)):
        change=ImageChops.difference(images[visits[a]],images[visits[b]])
        x,y,r,s=change.getbbox()
        assert 520<=x<r<757 and 337<=y<s<401
        regions.append([x,y,r,s])
    # Pixel stability proves which parts changed. Read the new labels on
    # the saved LCD before treating the preference change as confirmed.
    return dict(physical=False,synthetic=True,manual=True,visits=len(visits),
                same_session=True,changed_regions=regions,video=42,audio=66,guide=12,rgb=rgb)


if __name__=='__main__':
    action,n=sys.argv[1:]
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('fresh private session number required')
    if action=='audit':
        print(json.dumps(verify(n),indent=2))
    elif action=='run' and not (ROOT/(TAG+n)).exists():
        with patch.dict(renderer.PROFILES,{54:CARD}):
            main(TAG+n,'retire','stages',guest=Switch,home=True,renderer=54)
    else:
        raise ValueError('invalid action or existing private trial')
