"""Exercise the .061 Home preset buttons while a private PC63 AA session is parked."""
import json,sys
from hashlib import sha256
from PIL import ImageChops
from check89_fm import CARD,HOME,historical,fm_powerup
from check89_renderer import FRESH,Touch46,v,home_target,unconnected
from check89_guest import main
from check89_navikey import HEADER,marker,map_match
from check98_fm import ROOT,frame,digest,controls
from check89_wire import summarize
from fm122_fixture import Presets,FM1

TAG='mtls89renderPreset122'
BUTTONS=[(432+57*i,234,482+57*i,278) for i in range(6)]


def loaded(pic,reference):
    delta=ImageChops.difference(pic.crop(CARD),reference.crop(CARD))
    for x,y,r,b in BUTTONS:
        box=(x-CARD[0],y-CARD[1],r-CARD[0],b-CARD[1])
        if delta.crop(box).getbbox() is None:return False
        delta.paste((0,0,0),box)
    return delta.getbbox() is None


class Home122(Touch46):
    def route_begin(self):
        super().route_begin()
        fm_powerup(self.micom)
        r=self.micom.radio
        self.test_tuner=Presets(r)
        r.receive=self.test_tuner.receive
        self.reference=historical('oasis87/home40.png',HOME)
        self.state122=0
        self.first122=self.since122=None

    def launch_ready(self,pic):
        now=self.clock_ticks()
        if self.first122 is None:self.first122=now
        if now-self.first122>10*v.GUEST_TICKS_PER_SECOND:
            self.stop_reason='no-preset-home'
            self.report_key('no-preset-home')
            self.closing.set()
            return False
        if not self.test_tuner.reports or not loaded(pic,self.reference):
            self.since122=None
            return False
        if self.since122 is None:self.since122=now
        self.card122=pic.crop(CARD)
        return now-self.since122>=16384

    def ready_button(self,pic,now):
        p=self.test_tuner
        seq=p.choices
        current=p.radio.frequencies[FM1]
        if self.state122==0:
            if pic.crop(CARD)!=self.card122:return False
            assert not seq and current==94500
            self.report_key('select-four')
            self.state122=1
            self.at122=now
            self.tap(628,256)
        elif self.state122==1:
            if seq!=[3] or current!=101100 or now-self.at122<16384:return False
            if not all(pic.crop(BUTTONS[i])!=self.reference122(i) for i in (2,3)):return False
            if pic.crop((432,150,730,220))==self.reference.crop((432,150,730,220)):return False
            self.report_key('select-three')
            self.state122=2
            self.at122=now
            self.tap(571,256)
        else:
            return seq==[3,2] and current==94500 and now-self.at122>=16384 and pic.crop(CARD)==self.card122
        return False

    def reference122(self,i):
        x,y,r,b=BUTTONS[i]
        return self.card122.crop((x-CARD[0],y-CARD[1],r-CARD[0],b-CARD[1]))

    def route_end(self):
        result=super().route_end()
        t=self.test_tuner
        proof=dict(physical=False,synthetic=True,reports=t.reports,choices=t.choices,
                   tuner=t.radio.report(),events=self.history,phase=self.phase,stop=self.stop_reason)
        with (self.output.parent/'preset122.json').open('x') as f:json.dump(proof,f,indent=2)
        print('preset122',self.phase,self.stop_reason,t.reports,t.choices,flush=True)
        return result


def audit(n):
    folder=ROOT/(TAG+n)
    obs=json.loads((folder/'preset122.json').read_bytes())
    d=json.loads((folder/'closed89.json').read_bytes())
    c=json.loads((folder/'clock89.json').read_bytes())
    assert c['discovery'] and not c['terminal_time_error']
    ((ticks,utc),)=c['elapsed_utc_ms']
    assert abs(ticks-utc)<=2000
    assert not obs['physical'] and obs['synthetic'] and obs['reports'] and obs['choices']==[3,2]
    assert obs['tuner']['frequency_khz']==94500 and not obs['stop'] and obs['phase']=='end'
    assert not d['renderer']['physical'] and d['renderer']['trial']==FRESH[1] and d['renderer']['extra_sectors']==8
    assert d['kind']=='retire' and d['stop']=='guest_stopped' and d['goodbye'] and d['exit_seen'] and d['tls']
    assert d['restart'] and d['ack'][30]['keyframe'] and d['frames']==d['video']==len(d['ack'])==42
    assert sha256((folder/'stages64.bin').read_bytes()).hexdigest()==d['stage_sha']
    assert d['navi']['same_session'] and d['navi']['returned']
    assert len(d['surfaces'])==42 and all(x['ok'] for x in d['surfaces'])
    wire=summarize(d)
    assert wire['video']['count']==42 and wire['music']['count']==66 and wire['guide']['count']==12
    ev=obs['events']
    assert ev==d['navi']['events'] and [e['name'] for e in ev]==[
        'home','before','map','map-home','select-four','select-three','home-aa','granted','back']
    assert all(a['tick']<b['tick'] for a,b in zip(ev,ev[1:]))
    assert ev[6]['tick']-ev[3]['tick']<8*32768
    for e in ev[2:7]:
        assert e['video']==30 and e['parks']==1 and e['returns']==0 and e['focus']==[1,2]
    pics={e['name']:frame(folder,e['name']) for e in ev}
    assert all(digest(pics[e['name']])==e['image'] for e in ev)
    assert loaded(pics['home'],controls()[0])
    for k in ('map','map-home'):assert map_match(pics[k],unconnected())
    for k in ('select-four','select-three','home-aa'):assert home_target(pics[k],pics['home'])
    a,b,cards=[pics[k].crop(CARD) for k in ('select-four','select-three','home-aa')]
    assert a==cards==pics['home'].crop(CARD) and a!=b
    for i,box in enumerate(BUTTONS):
        assert (pics['select-three'].crop(box)!=pics['select-four'].crop(box))==(i in (2,3))
    for k,no in [('before',29),('back',41)]:assert marker(HEADER+pics[k].tobytes(),no*11)['ok']
    return dict(**obs,clock=c,same_session=True,ack=121)


if __name__=='__main__':
    from check122_presets import Home122 as Guest
    action,n=sys.argv[1:]
    if not __debug__ or not n.isascii() or not n.isdecimal():raise ValueError('numbered PC test only')
    if action=='run' and not (ROOT/(TAG+n)).exists():
        controls()
        main(TAG+n,'retire','stages',guest=Guest,home=True,renderer=63)
    elif action=='audit':
        print(json.dumps(audit(n),indent=2))
    else:raise ValueError('fresh folder required')
