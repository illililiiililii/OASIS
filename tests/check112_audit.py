"""Validate the CE settings pixels, touch sequence and independent map oracle."""
from hashlib import sha256
import sys,json
from PIL import Image,ImageChops
from check111_controls import TAGS,ROOT,Controls,renderer,home_target
from check89_navikey import HEADER,ENTRY,map_match
from check89_renderer import unconnected
from check89_wire import summarize
from check89_closed import spectral
from check89_pilot import clips,pin


def changes(a,b):
    diff=ImageChops.difference(a,b)
    return dict(box=diff.getbbox(),pixels=sum(any(p) for p in diff.get_flattened_data()))


def fetch(profile,n):
    folder=ROOT/(TAGS[profile]+n)
    r=json.loads((folder/'closed89.json').read_bytes())
    assert r['renderer']['trial']==renderer.PROFILES[profile][1] and not r['renderer']['physical']
    assert r['kind']=='retire' and r['stop']=='guest_stopped' and r['tls'] and r['guest_version']
    assert r['guide']==12 and r['audio_sent']==66 and r['media'] and r['restart'] and r['asc']
    assert r['pilot']=={str(i):pin(clips(i)) for i in (36,37)}
    assert sha256((folder/'stages64.bin').read_bytes()).hexdigest()==r['stage_sha']
    clock=json.loads((folder/'clock89.json').read_bytes())
    assert clock['discovery'] and not clock['terminal_time_error']
    ((ticks,utc),)=clock['elapsed_utc_ms']
    assert abs(ticks-utc)<=2000
    events=r['navi']['events']
    assert r['navi']['same_session'] and all(a['tick']<b['tick'] for a,b in zip(events,events[1:]))
    names=['home','before','map','map-home','menu-contact']+[
        f'visit{i}-{tag}' for i,(tag,_) in enumerate(Controls.steps[:21])]
    assert [e['name'] for e in events[:len(names)]]==names
    photos={}
    for e in events:
        name=e['name']
        with Image.open(folder/('nav-'+name+'.png')) as im:
            assert im.mode=='RGB' and im.size==(800,480)
            assert sha256(HEADER+im.tobytes()).hexdigest()==e['image']
            assert name not in photos
            photos[name]=im.copy()
        if name.startswith('visit'):
            assert e['focus']==[1,2] and e['video']==30 and e['parks']==1 and e['returns']==0
    with Image.open(folder/'first-home100.png') as im:
        assert photos['home']==im.copy()
    by_visit=[photos[k] for k in names[5:]]
    for i,j in [(4,6),(4,10),(4,14),(4,19),(3,20),(11,16),(12,13),(15,18)]:
        assert by_visit[i]==by_visit[j],(i,j)
    return folder,r,photos,by_visit


def audit(n,profile=63):
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('numbered PC run required')
    _,bad,old,before=fetch(60,'1')
    assert not bad['exit_seen'] and not bad['navi']['returned']
    missing=changes(old['map'],old['incomplete-full-map'])
    assert missing==dict(box=ENTRY,pixels=4104)
    mid,failed,prior,retire=fetch(62,'1')
    assert not failed['exit_seen'] and not failed['navi']['returned']
    assert changes(prior['map'],prior['incomplete-full-map'])==missing
    assert (mid/'test.serial.log').read_bytes().count(b'O112 00000000001000000000')==1
    folder,r,pics,views=fetch(profile,n)
    assert views==retire
    for i,(a,b) in enumerate(zip(before,views,strict=True)):
        if i in (12,13,17):
            x,y,w,h=changes(a,b)['box']
            assert 520<=x<w<=764 and 345<=y<h<=395
        else:assert a==b,i
    toggle=changes(views[4],views[5])
    assert toggle==dict(box=(585,225,752,259),pixels=2702)
    for i,colors in [(4,[(239,247,255),(57,85,123)]),(5,[(33,125,214),(239,247,255)])]:
        assert [views[i].getpixel((x,242)) for x in (693,735)]==colors
    assert changes(views[4],views[15])==dict(box=(580,361,685,378),pixels=731)
    x,y,w,h=changes(views[12],views[17])['box']
    assert 520<x<w<742 and 345<y<h<395
    assert list(pics)[-4:]==['visit21-full-map','visit22-home-return','granted','back']
    assert [e['name'] for e in r['navi']['events'][5:-2]]==[
        f'visit{i}-{tag}' for i,(tag,_) in enumerate(Controls.steps)]
    assert map_match(pics['visit21-full-map'],unconnected()) and home_target(pics['visit22-home-return'],pics['home'])
    assert pics['map'].crop(ENTRY)==pics['visit21-full-map'].crop(ENTRY)
    nav=r['navi']
    assert nav['returned'] and nav['phase']=='end' and nav['status_visits']==len(Controls.steps)==23
    assert nav['counts']==[3,3,1,1,2,[0]*8,[1,2,1]]
    assert r['exit_seen'] and r['goodbye'] and r['video']==r['frames']==len(r['ack'])==42
    assert r['ack'][30]['keyframe'] and len(r['surfaces'])==42 and all(a['ok'] for a in r['surfaces'])
    trace=(folder/'test.serial.log').read_bytes()
    for key in [b'O110 other',b'O110 map clock',b'O110 fresh entry',b'O62 park',b'O62 resume',
                b'Android Auto projection listener stopped.',b'event=manual_session_ended_window_destroyed']:
        assert trace.count(key)==1,key
    assert trace.index(b'O110 other')<trace.index(b'O110 map clock')<trace.index(b'O110 fresh entry')<trace.index(b'O62 resume')
    wire=summarize(r)
    return dict(synthetic=True,physical=False,profile=profile,missing_before=missing,missing_after=0,
                toggle_change=toggle,restore=changes(views[4],views[19]),visits=nav['status_visits'],
                retired=trace.count(b'O112 retired repaint'),return_via_touch=True,
                frames=wire['video']['count'],aac=wire['music']['count'],guide=wire['guide']['count'],
                signal=spectral(folder/'synthetic.wav'),goodbye=True,exit_seen=True,
                rgb={k:sha256(v.tobytes()).hexdigest() for k,v in pics.items()})


if __name__=='__main__':
    print(json.dumps(audit(*sys.argv[1:]),indent=2))
