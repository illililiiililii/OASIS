"""Locate the first rejected field on PC56. Never grant Home on an unmatched shot."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from PIL import Image, ImageChops

from check100_trace import ROOT, TAG, TRACE, full_pane
from check89_navikey import HEADER, BUTTON, ENTRY
from check93_manual import visible_hint

DOC=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'
EARLY='563440ff81a6bb0ef5775edb67129678ba92236f9f36b6f00917965b94131678'


def inspect(n,*,panel=False):
    if not __debug__ or n not in (('1',) if panel else ('1','3')):
        raise ValueError('known private CE checkpoints only')
    initial=n=='1' and not panel
    tag,trial=TAG,TRACE
    if panel:
        from check103_panel import PANEL as trial,TAG as tag
    folder=ROOT/(tag+n)
    data=json.loads((folder/'closed89.json').read_bytes())
    clock=json.loads((folder/'clock89.json').read_bytes())
    log=(folder/'test.serial.log').read_bytes()
    assert data['renderer']['trial']==(EARLY if initial else trial[1])
    assert data['renderer']['extra_sectors']==8 and data['renderer']['physical'] is False
    assert data['kind']=='retire' and data['stop']=='guest_stopped' and data['tls']
    assert data['audio_sent']==66 and data['guide']==12
    assert data['video']==data['frames']==len(data['ack'])==(30 if initial else 42)
    assert sha256((folder/'stages64.bin').read_bytes()).hexdigest()==data['stage_sha']
    assert clock['discovery'] and not clock['terminal_time_error']
    ((ticks,utc),)=clock['elapsed_utc_ms']
    assert abs(ticks-utc)<=2000
    nav=data['navi']
    assert nav['same_session'] and not nav['map_button_returned'] and nav['status_visits']==20
    expected=[b'O89 launch saved',b'O62 park',b'O63 exposed',b'CreateShot(24)',
              b'CreateShot(28)',b'CreateShot(101)',b'CreateShot(12)']
    if initial:
        assert not data['exit_seen'] and not data['goodbye'] and not nav['returned']
        assert not nav['manual_key'] and not visible_hint(log) and b'O89 identity' not in log
        assert nav['counts']==[2,2,1,0,2,[0]*8,[1,2]]
        missing='incomplete-return'
    else:
        assert data['restart'] and data['ack'][30]['keyframe']
        assert data['exit_seen'] and data['goodbye'] and nav['phase']=='end'
        assert nav['returned'] and nav['manual_key'] and nav['counts']==[2,2,1,1,3,[0]*8,[1,2,1]]
        assert visible_hint(log)==[('map_return93',True),('map_return93',False)]
        expected.append(b'O89 identity')
        missing='missing-manual-key'
    expected.extend((b'O100 shot',b'O63 display'))
    if not initial:
        expected.append(b'O62 resume')
    start=0
    for label in expected:
        start=log.index(label,start)+len(label)
    assert log.count(b'O100 ')==log.count(b'O62 park')==1
    previous=json.loads((DOC/'route99-fields.json').read_bytes())['images']
    names=list(previous)
    if initial:
        assert names[-3:]==['missing-manual-key','granted','back']
        names=names[:-3]+[missing]
    events=nav['events']
    assert [e['name'] for e in events]==names
    assert all(x['tick']<y['tick'] for x,y in zip(events,events[1:]))
    pictures={}
    for e in events:
        name=e['name']
        with Image.open(folder/('nav-'+name+'.png')) as im:
            assert im.mode=='RGB' and im.size==(800,480)
            assert sha256(HEADER+im.tobytes()).hexdigest()==e['image']
            if name!='home':
                key='missing-manual-key' if name==missing else name
                assert sha256(im.tobytes()).hexdigest()==previous[key],name
            pictures[name]=im.copy()
        if name.startswith('visit') or name==missing:
            assert e['focus']==[1,2] and e['video']==30 and e['parks']==1 and not e['returns']
    diff=ImageChops.difference(pictures['map'],pictures[missing])
    assert diff.getbbox()==ENTRY and sum(any(p) for p in diff.get_flattened_data())==4104
    result=dict(physical=False,synthetic=True,passed_map_return=False,first_difference='shot',
                trial=data['renderer']['trial'],log_order=[label.decode() for label in expected],
                missing_pixels=4104,visits=20,video=data['video'],acks=len(data['ack']),
                manual=nav['manual_key'],goodbye=data['goodbye'],focus=nav['counts'][-1],
                discovery_elapsed_ms=[ticks,utc])
    if not initial:
        first=Image.open(folder/'first-home100.png')
        ready=pictures['home']
        assert first.mode=='RGB' and first.size==ready.size and first.crop(BUTTON)==ready.crop(BUTTON)
        assert ready.crop((420,370,785,474))==pictures['menu-contact'].crop((420,370,785,474))
        with Image.open(DOC.parent/'oasis89/quick89-home.png') as old:
            assert full_pane(ready,old.convert('RGB'))
        result.update(first=sha256(first.tobytes()).hexdigest(),complete=sha256(ready.tobytes()).hexdigest(),
                      paint_changes=ImageChops.difference(first,ready).getbbox())
    return result


if __name__=='__main__':
    number,=sys.argv[1:]
    print(json.dumps(inspect(number),indent=2))
