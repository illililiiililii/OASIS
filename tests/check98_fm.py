"""Closed control for feature 3. Require the original PC49 FM card and an AA round trip."""
from hashlib import sha256
import json
import sys
from PIL import Image

from check89_fm import FM,station,historical,HOME,STATION,CARD,main
from check89_live import ROOT
from check89_navikey import DOC,HEADER,marker,map_match
from check89_renderer import AUDIO,AUDIO_PIN,home_target,unconnected

OLD='mtls89renderTouchFM1'
TAG='mtls89renderTouchFM3'
EXPECTED=['home','before','map','map-home','home-fm','fm','fm-nav',
          'fm-map-home','home-aa','granted','back']


def frame(directory,key):
    p=directory/('nav-'+key+'.png')
    assert p.resolve(strict=True)==p
    with Image.open(p) as im:
        assert im.mode=='RGB' and im.size==(800,480)
        return im.copy()


def digest(im):
    return sha256(HEADER+im.tobytes()).hexdigest()


def controls():
    if not __debug__:
        raise ValueError('checked control required')
    old=json.loads((DOC/'oasis89/fm89-clock.json').read_bytes())
    assert old['tag']==OLD and not old['physical'] and not old['confirmed_roundtrip']
    assert old['clock']['terminal_time_error'] and not old['clock']['discovery']
    assert old['clock']==json.loads((ROOT/OLD/'clock89.json').read_bytes())
    assert AUDIO.resolve(strict=True)==AUDIO and sha256(AUDIO.read_bytes()).hexdigest()==AUDIO_PIN
    im=frame(ROOT/OLD,'home')
    assert digest(im)==old['initial_home']
    fm=historical('oasis87/home40.png',HOME)
    dial=historical('oasis88/enhanced-fm.png',STATION)
    assert fm.crop(CARD)==im.crop(CARD) and not station(im,dial)
    return fm,dial


def audit(*,pc63=None,bands=False,tuner=False):
    if (bands or tuner) and (pc63 is None or bands and tuner):raise ValueError('one PC63 radio test required')
    expected=(EXPECTED[:5]+['opened','fm','fm-two','am','fm-one']+EXPECTED[6:]) if bands else EXPECTED
    if tuner:expected=EXPECTED[:5]+['opened','fm','dmb','fm-one']+EXPECTED[6:]
    fm,dial=controls()
    pin,extra,profile=AUDIO_PIN,5,49
    if pc63 is None:
        folder=ROOT/TAG
    else:
        from check89_renderer import FRESH
        if not pc63.isascii() or not pc63.isdecimal():
            raise ValueError('numbered PC63 test only')
        image,pin,extra=FRESH
        assert sha256(image.read_bytes()).hexdigest()==pin
        profile=63
        folder=ROOT/(('mtls89renderTuner137' if tuner else 'mtls89renderBands129' if bands else 'mtls89renderFM118')+pc63)
    v=json.loads((folder/'closed89.json').read_bytes())
    clock=json.loads((folder/'clock89.json').read_bytes())
    assert clock['discovery'] and not clock['terminal_time_error']
    ((ticks,utc),)=clock['elapsed_utc_ms']
    assert abs(ticks-utc)<=2000
    from check_a011_controls import TUNERS
    if tuner and pc63 in TUNERS:
        from check_a011_controls import receipts,summary
        assert v['renderer']==summary(receipts(TUNERS[pc63]))
        profile=64
    else:
        assert v['renderer']['trial']==pin and v['renderer']['extra_sectors']==extra and not v['renderer']['physical']
    assert v['kind']=='retire' and v['tls'] and v['exit_seen'] and v['goodbye']
    assert v['stop']=='guest_stopped' and v['restart'] and v['ack'][30]['keyframe']
    assert v['frames']==v['video']==len(v['ack'])==42 and v['audio_sent']==66 and v['guide']==12
    assert sha256((folder/'stages64.bin').read_bytes()).hexdigest()==v['stage_sha']
    nav=v['navi']
    assert nav['returned'] and nav['same_session'] and nav['phase']=='end' and not nav['fm_stop']
    events=nav['events']
    assert [e['name'] for e in events]==expected
    assert all(a['tick']<b['tick'] for a,b in zip(events,events[1:]))
    screens={k:frame(folder,k) for k in expected}
    for e in events:
        assert digest(screens[e['name']])==e['image']
    for e in events[2:-2]:
        assert e['video']==30 and e['focus']==[1,2] and e['parks']==1 and e['returns']==0
    assert events[-1]['focus']==[1,2,1] and events[-1]['video']==42
    assert events[-1]['parks']==events[-1]['returns']==1
    for k in ('home','home-fm','home-aa'):
        assert screens[k].crop(CARD)==fm.crop(CARD)
    for k in ('home-fm','home-aa'):
        assert home_target(screens[k],screens['home'])
    for k in (('opened','fm','fm-one','fm-nav') if bands or tuner else ('fm','fm-nav')):
        assert station(screens[k],dial)
    for k in ('map','map-home','fm-map-home'):
        assert map_match(screens[k],unconnected())
    for k,no in (('before',29),('back',41)):
        assert marker(HEADER+screens[k].tobytes(),no*11)['ok']
    return dict(physical=False,synthetic=True,renderer=profile,clock=clock,events=events,
                same_session=True,video_ack=42,guide=12,goodbye=True)


if __name__=='__main__':
    action,=sys.argv[1:]
    if action=='preflight':
        controls()
        print('PC49 closed FM control verified')
    elif action=='run' and not (ROOT/TAG).exists():
        controls()
        main(TAG,'retire','stages',guest=FM,home=True,renderer=49)
    elif action=='audit':
        print(json.dumps(audit(),indent=2))
    else:
        raise ValueError('no arbitrary input or repeat')
