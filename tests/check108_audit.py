"""Closed CE trace only. Compare actual LCD crops and both audio markers."""
from hashlib import sha256
import json
import re
import sys

from PIL import Image,ImageChops
from check104_signal import audit
from check108_route import ROOT,TAG,Route108,verify_route
from check93_manual import visible_hint


def inspect(n):
    audio=audit(n,route108=True)
    folder=ROOT/(TAG+'Route'+n)
    serial=(folder/'test.serial.log').read_bytes()
    data=json.loads((folder/'closed89.json').read_bytes())
    # The live launcher stores a tuple, JSON decodes the same counters as a list.
    nav=data['navi']
    verify_route(dict(data,navi=dict(nav,counts=tuple(nav['counts']))))
    assert data['renderer']['extra_sectors']==8
    with Image.open(folder/'first-home100.png') as first, Image.open(folder/'nav-home.png') as ready:
        assert first==ready
    assert visible_hint(serial)==[('map_return93',True),('map_return93',False)]
    bits,=re.findall(rb'O108 ([01]{16})\r\n',serial)
    assert serial.count(b'O100 shot\r\n')==1
    fields=('projection','owner','renderer','gui_pid','shot_belongs','render_belongs',
            'owner_belongs','old_thread_missing','binding72','foreground_shot12',
            'zero_bounds','render_bounds','owner_bounds','projection_hidden','no_touch','display_safe')
    witnesses=dict(zip(fields,(b==49 for b in bits),strict=True))
    events=data['navi']['events']
    visits=[f'visit{i}-{tag}' for i,(tag,_) in enumerate(Route108.steps[:-1])]
    names=['home','before','map','map-home','menu-contact',*visits,'missing-manual-key','granted','back']
    assert [e['name'] for e in events]==names and events[-1]['focus']==[1,2,1]
    assert events[1]['tick']<=audio['peer']['park_full_loss']<=events[2]['tick']
    rgb={}
    pics=[]
    for e in events[5:-3]:
        assert e['video']==30 and e['focus']==[1,2] and e['parks']==1 and not e['returns']
        with Image.open(folder/('nav-'+e['name']+'.png')) as pic:
            pics.append(pic.copy())
            rgb[e['name']]=sha256(pic.tobytes()).hexdigest()
    for a,b in ((6,16),(10,5),(9,13),(11,12)):
        assert pics[a]==pics[b]
    regions=[]
    for a,b in ((8,9),(6,11)):
        x,y,r,s=ImageChops.difference(pics[a],pics[b]).getbbox()
        assert 520<=x<r<757 and 337<=y<s<401
        regions.append([x,y,r,s])
    return dict(physical=False,bt_output_verified=False,manual_return=True,map_button=False,
                rgb=rgb,changes=regions,identity=witnesses,signal=audio)


if __name__=='__main__':
    n,=sys.argv[1:]
    print(json.dumps(inspect(n),indent=2))
