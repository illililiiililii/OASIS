"""Closed CE: compare PC63 touch return under external and wired music."""
from hashlib import sha256
import json
import sys
from PIL import Image
from check114_external import ROOT,PREFIX,Controls
from check104_signal import audit
from check112_audit import changes,fetch,ENTRY,map_match,home_target,unconnected


def compare(n,*,panel=False,ten=False,long=False):
    if long and not (panel and ten):raise ValueError('private ten-slot PC63 only')
    if ten and not panel:raise ValueError('private PC63 panel only')
    if panel:
        from check136_profiles import PANEL142,PANEL145,PANEL159
        signal=audit(n,route108=True,controls114=True,waiting=True,present109=True,
                     worker='Worker',guidance117=True,refill120=True,deep121=True,commit123=True,
                     prime125=True,scan127=True,serial128=True,queue132=True,nine135=not ten,
                     extra='View' if long else 'TenPanel' if ten else 'Panel')
        folder=ROOT/((PANEL159 if long else PANEL145 if ten else PANEL142)+n)
    else:
        signal=audit(n,route108=True,controls114=True)
        folder=ROOT/(PREFIX+n)
    data=json.loads((folder/'closed89.json').read_bytes())
    _,usb,reference,_=fetch(63,'1')
    assert usb['navi']['returned']
    events=data['navi']['events']
    assert [e['name'] for e in events]==list(reference)
    assert [p['h264_sha256'] for p in data['ack']]==[p['h264_sha256'] for p in usb['ack']]
    assert [x['sha256'] for x in data['surfaces']]==[x['sha256'] for x in usb['surfaces']]
    photos={}
    for e in events:
        if e['name'].startswith('visit'):
            assert e['focus']==[1,2] and e['video']==30 and e['parks']==1 and not e['returns']
        with Image.open(folder/('nav-'+e['name']+'.png')) as im:
            photos[e['name']]=im.copy()
    with Image.open(folder/'first-home100.png') as im:
        assert im.mode=='RGB' and im.size==(800,480) and im.tobytes()==photos['home'].tobytes()
    assert len(photos)==len(events)
    views=[photos[f'visit{i}-{k}'] for i,(k,_) in enumerate(Controls.steps)]
    for i,j in [(4,6),(4,10),(4,14),(4,19),(3,20),(11,16),(12,13),(15,18)]:
        assert views[i]==views[j],(i,j)
    assert map_match(views[21],unconnected()) and home_target(views[22],photos['home'])
    assert views[21].crop(ENTRY)==photos['map'].crop(ENTRY)
    for i in [0,1,2,3,7,8,9,11,16,20,21]:
        assert views[i]==reference[f'visit{i}-{Controls.steps[i][0]}'],i
    assert views[4]==reference['visit15-pending'] and views[15]==reference['visit4-startup']
    assert changes(views[22],reference['visit22-home-return'])==dict(box=(542,184,759,261),pixels=2038)
    toggle=changes(views[4],views[5])
    assert toggle==dict(box=(585,225,752,259),pixels=2702)
    for i,j in ((4,15),(12,17)):
        x,y,r,b=changes(views[i],views[j])['box']
        assert 520<x<r<742 and 345<y<b<395
    trace=(folder/'test.serial.log').read_bytes()
    keys=[b'O62 park',b'O110 other',b'O110 map clock',b'O110 fresh entry',b'O62 resume']
    assert all(trace.count(k)==1 for k in keys)
    assert [trace.index(k) for k in keys]==sorted(trace.index(k) for k in keys)
    for k in [b'Android Auto projection listener stopped.',b'event=manual_session_ended_window_destroyed']:
        assert trace.count(k)==1
    return dict(synthetic=True,physical=False,bt_speaker_confirmed=False,automatic_resume_confirmed=False,
                views=len(views),pixels_missing=0,via_touch=True,matched_video_frames=len(data['ack']),
                media_change=changes(views[12],views[17]),audio=signal,
                rgb={k:sha256(v.tobytes()).hexdigest() for k,v in photos.items()})


if __name__=='__main__':
    print(json.dumps(compare(*sys.argv[1:]),indent=2))
