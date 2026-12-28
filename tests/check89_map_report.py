"""Check the real PC44 Home contact, not just video focus or a map rectangle."""
from hashlib import sha256
import json
import sys

from PIL import Image

from check89_camera import ROOT, DOC
from check89_display import PC44_MAP, unconnected
from check89_navikey import HEADER, MAP, reference, map_match, distinct


def validate(route, closed, clock, *, touch=False):
    assert closed['navi']==route and route['same_session']
    assert closed['kind']=='retire' and closed['stop']=='guest_stopped'
    assert clock['tick_hz']==32768 and clock['discovery'] and not clock['terminal_time_error']
    assert len(clock['elapsed_utc_ms'])==1
    guest,wall=clock['elapsed_utc_ms'][0]
    assert abs(guest-wall)<=2000
    assert all(closed[k] for k in ('tls','media','asc','restart','guest_version'))
    assert (closed['audio_sent'],closed['guide'])==(66,12)
    assert all(s['ok'] and s['n']==i for i,s in enumerate(closed['surfaces'],1))
    events=route['events']
    assert [e['name'] for e in events[:2]]==['home','before']
    assert events[0]['video']==0 and events[1]['video']==30 and events[1]['focus']==[1]
    assert all(a['tick']<b['tick'] for a,b in zip(events,events[1:]))
    assert not any(route['counts'][5])
    passed=route['returned']
    n=42 if passed else 30
    assert closed['frames']==len(closed['ack'])==closed['video']==len(closed['surfaces'])==n
    if passed:
        assert closed['ack'][30]['keyframe']
        assert closed['exit_seen'] and closed['goodbye'] and route['phase']=='end'
        middle=['map-home','home-aa'] if touch else ['second']
        assert [e['name'] for e in events[2:]]==['map',*middle,'granted','back']
        assert events[3]['tick']-events[2]['tick']>=(450*32768+999)//1000
        if touch:
            assert events[4]['tick']-events[3]['tick']>=(350*32768+999)//1000
            assert route['counts'][:2]==[2,2]
        assert [e['video'] for e in events[2:]]==[30]*(len(middle)+2)+[42]
        assert [e['focus'] for e in events[2:]]==[[1,2]]*(len(middle)+1)+[[1,2,1],[1,2,1]]
        assert events[-1]['parks']==events[-1]['returns']==1
        assert route['counts'][2:5]==[1,1,1 if touch else 2]
    else:
        assert route['phase']=='park' and len(events)==2
        assert not closed['exit_seen'] and not closed['goodbye']
        assert route['counts'][2:5]==[1,0,1] and route['counts'][-1]==[1,2]
    return passed


def report(tag):
    if not __debug__ or not tag.startswith('mtls89map') or not tag[9:].isdigit():
        raise ValueError('numbered private PC observations only')
    root=ROOT/tag
    assert root.resolve()==root
    def read(name):
        path=root/name
        assert path.resolve()==path
        return json.loads(path.read_bytes())
    o=read('owners89.json')
    c=read('closed89.json')
    clock=read('clock89.json')
    assert o['physical'] is False and o['tick']==c['end']
    assert o['scope']=='PC44' and o['comparisons']['pinned']==PC44_MAP
    assert sha256((root/'stages64.bin').read_bytes()).hexdigest()==c['stage_sha']
    route=o['route']
    good=validate(route,c,clock)
    assert o['failed']==(None if good else 'no-confirmed-map-within-8s')
    def image(name):
        with Image.open(root/('nav-'+name+'.png')) as im:
            assert im.size==(800,480)
            return im.convert('RGB')
    for e in route['events']:
        assert sha256(HEADER+image(e['name']).tobytes()).hexdigest()==e['image']
    pic=image('map' if good else 'incomplete')
    ctrl=unconnected()
    assert map_match(pic,ctrl)==good
    differences=dict(pinned=PC44_MAP,installed=distinct(pic,ctrl),
                     previous=distinct(pic,reference('base-map.png',MAP)))
    # PIL boxes are tuples, persisted JSON arrays are lists.
    assert json.loads(json.dumps(differences))==o['comparisons']
    parked=[r[1:] for r in o['observations'] if r[0]=='parked']
    assert parked
    return dict(tag=tag,physical=False,scope=o['scope'],received=c['video'],
                audio=c['audio_sent'],guide=c['guide'],goodbye=c['goodbye'],
                exit_seen=c['exit_seen'],capture_end=c['end'],failure=o['failed'],
                route=route,comparisons=o['comparisons'],parked=parked,stage=c['stage_sha'])


if __name__=='__main__':
    for tag in sys.argv[1:]:
        rec=report(tag)
        out=DOC/'oasis89'/(tag+'-route.json')
        blob=(json.dumps(rec,indent=2)+'\n').encode()
        if out.exists():assert out.read_bytes()==blob
        else:
            with out.open('xb') as f:f.write(blob)
        print(tag,rec['route']['returned'],rec['failure'],rec['parked'])
