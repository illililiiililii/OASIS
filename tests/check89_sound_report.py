"""Verify the Home device row separately while preserving each LCD rejection."""
import json
from hashlib import sha256
from PIL import Image
from check89_occluded import rejection,ROOT,DOC
from check89_renderer import home_target

FOLDER=DOC/'oasis89'
VOLUME='fd6c3751535c1d713da348e0e84b323a2e0ae4749d277feca511b017d38b3bdc'


def check():
    first='mtls89renderTouchAudio1'
    second='mtls89renderTouchAudioLive2'
    def read(tag,name):
        path=ROOT/tag/name
        assert path.resolve()==path
        return json.loads(path.read_bytes())
    def picture(path):
        with Image.open(path) as im:
            assert im.size==(800,480) and im.mode=='RGB'
            return im.copy()
    def card(pic):return sha256(pic.crop((416,78,784,356)).tobytes()).hexdigest()
    reference=picture(FOLDER/'sound89-idle.png')
    pin=card(reference)
    matches=[]
    for tag in (first,second):
        rec=rejection(tag)
        assert rec==json.loads((FOLDER/(tag+'-rejected.json')).read_bytes())
        assert rec['accepted'] is False and rec['exit_seen'] and rec['goodbye']
        assert rec['retained'] and [i['n'] for i in rec['bad']]==[1]
        assert rec['bad'][0]['sha256']==VOLUME
        assert (ROOT/tag/'bad-marker1.png').read_bytes()==(FOLDER/'sound89-volume.png').read_bytes()
        assert rec['video']==42 and rec['audio']==66 and rec['guide']==12
        assert rec['route']['returned'] and rec['route']['same_session']
        assert all(rec['images'].values())
        home=picture(ROOT/tag/'nav-home.png')
        after=picture(ROOT/tag/'nav-home-aa.png')
        assert home_target(after,home) and card(after)==pin
    for tag in ['mtls89map2','mtls89renderKeysSession1','mtls89renderTouchSession1',first,second]:
        s=read(tag,'closed89.json')['surfaces'][0]
        assert s['n']==1 and not s['ok'] and s['sha256']==VOLUME
        matches.append(tag)
    info=read(second,'audio-home.json')
    assert info['physical'] is False and info['au']==66
    ticks={e['name']:e['tick'] for e in rec['route']['events']}
    assert info['ack']<ticks['before']<ticks['map-home']<info['contact_ready']<info['stop_sent']
    assert ticks['home-aa']-info['stop_sent']>=65536
    before=picture(ROOT/second/'active-audio.png')
    assert info['active_frame']==sha256(before.tobytes()).hexdigest()
    assert home_target(before,home) and card(before)==pin
    return dict(physical=False,setting='USB',wave_before_stop='not held',wave_after_stop='not held',
                card_rgb=pin,observed=info,home_tick=ticks['home-aa'],primary_pass=False,
                initial_popup_frame=VOLUME,matching_rejections=matches)


if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    rec=check()
    target=FOLDER/'sound89.json'
    raw=(json.dumps(rec,indent=2)+'\n').encode()
    if target.exists():assert raw==target.read_bytes()
    else:
        with target.open('xb') as f:f.write(raw)
    print(rec['card_rgb'],len(rec['matching_rejections']))
