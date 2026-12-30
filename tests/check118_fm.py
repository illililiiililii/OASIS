"""Exact original FM station, touch and navigation proof on the PC63 settings build."""
from hashlib import sha256
import json
import sys
from check98_fm import ROOT,FM,main,controls,audit
from check89_renderer import FRESH
from check89_wire import summarize
from check89_closed import spectral

TAG='mtls89renderFM118'


def first_failure():
    """Keep the first empty card distinct from subsequent FM key trials."""
    from check89_fm import CARD
    from check98_fm import OLD,frame
    from PIL import Image
    fm,_=controls()
    folder=ROOT/(TAG+'1')
    trace=(folder/'test.serial.log').read_bytes()
    clock=json.loads((folder/'clock89.json').read_bytes())
    assert not clock['discovery'] and not clock['terminal_time_error']
    assert not (folder/'closed89.json').exists() and not (folder/'nav-home.png').exists()
    assert trace.count(b'I30_HOME enter')==1 and not trace.count(b'I30_HOME radio snapshot received')
    assert (ROOT/OLD/'test.serial.log').read_bytes().count(b'I30_HOME radio snapshot received')>=1
    lcd=(folder/'lcd.png').read_bytes()
    assert sha256(lcd).hexdigest()=='81649ead472c6b3e3f357eeb18537e8b1f0490207c61895bbbdfe9aeebfffaeb'
    with Image.open(folder/'lcd.png') as im:
        prior=frame(ROOT/'mtls89renderExternal104RouteControls2','home')
        assert im.convert('RGB')==prior and prior.crop(CARD)!=fm.crop(CARD)
    return dict(physical=False,pass_fm=False,empty_home=True,radio_snapshots=0,clock=clock,
                lcd_sha256=sha256(lcd).hexdigest(),prior_control='External104RouteControls2',
                fm_card_sha256=sha256(fm.crop(CARD).tobytes()).hexdigest(),
                empty_card_sha256=sha256(prior.crop(CARD).tobytes()).hexdigest())


def check(n,*,control=False):
    from check98_fm import TAG as reference
    proof=audit(pc63=None if control else n)
    folder=ROOT/(reference if control else TAG+n)
    data=json.loads((folder/'closed89.json').read_bytes())
    assert proof['renderer']==(49 if control else 63) and data['navi']['same_session']
    assert len(data['surfaces'])==42 and all(s['ok'] for s in data['surfaces'])
    wire=summarize(data)
    assert wire['video']['count']==42 and wire['guide']['count']==12 and wire['music']['count']==66
    times={item['name']:item['tick'] for item in proof['events']}
    delta=times['home-aa']-times['home-fm']
    assert 0<delta<=16*32768
    def ms(a,b):
        return round((times[b]-times[a])*1000/32768,3)
    trace=(folder/'test.serial.log').read_bytes()
    for marker in (b'O62 park',b'O62 resume',b'Android Auto projection listener stopped.',
                   b'event=manual_session_ended_window_destroyed'):
        assert trace.count(marker)==1
    return dict(**proof,physical_fm_audio=False,wire_ack=121,synthetic_audio=spectral(folder/'synthetic.wav'),
                home_fm_ms=ms('home-fm','fm'),fm_map_ms=ms('fm-nav','fm-map-home'),
                card_roundtrip_ms=ms('home-fm','home-aa'),aa_return_ms=ms('home-aa','granted'))


if __name__=='__main__':
    action,n=sys.argv[1:]
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('numbered private CE test only')
    if action=='failure' and n=='1':
        print(json.dumps(first_failure(),indent=2))
    elif action=='control' and n=='3':
        print(json.dumps(check(n,control=True),indent=2))
    elif action=='audit':
        print(json.dumps(check(n),indent=2))
    elif action=='run' and not (ROOT/(TAG+n)).exists():
        controls()
        assert sha256(FRESH[0].read_bytes()).hexdigest()==FRESH[1]
        main(TAG+n,'retire','stages',guest=FM,home=True,renderer=63)
    else:
        raise ValueError('no repeat or alternate files')
