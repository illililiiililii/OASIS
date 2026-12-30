"""PC63. Park AA and change OEM bands using only a private virtual panel."""
import json
from queue import SimpleQueue
from hashlib import sha256
import sys

from check89_fm import FM,Touch46,main,v,screen,station,PARK,RESUME
from check89_renderer import FRESH
from check89_wire import summarize
from check98_fm import ROOT,audit,controls,frame
from check95_media import BODIES

TAG='mtls89renderBands129'
STEPS=(('fm','fm1',129,94500),('fm-two','fm2',130,101100),
       ('am','am',113,999),('fm-one','fm1',129,94500))


def matches(image,key):
    return image is not None and sha256(image.crop((0,80,800,480)).tobytes()).hexdigest()==BODIES[key]


class Bands(FM):
    def route_begin(self):
        super().route_begin()
        assert self.controls is None and self.radio is self.micom.radio
        self.controls=SimpleQueue()
        self.operator_media=True
        self.records=[]
        self.touch_seen=None
        self.stable=None

    def inspect_projection(self):
        if self.stop_reason=='band-timeout':return
        if self.phase!='opening-fm' or len(self.records)==len(STEPS):
            return super().inspect_projection()
        Touch46.inspect_projection(self)
        now=self.clock_ticks()
        p=self.phone_port
        u=self.uart.output
        assert p.tls is self.owner89 and p.sent==p.acks==30 and not p.in_flight
        assert u.count(PARK)==1 and not u.count(RESUME) and p.focus==2
        if now-self.fm_tap>16*v.GUEST_TICKS_PER_SECOND:
            self.stop_reason='band-timeout'
            self.report_key('timed-out')
            print('band timeout',len(self.records),self.micom.radio.report(),self.micom.radio.selected,flush=True)
            self.closing.set()
            return
        idx=len(self.records)
        key,body,band,khz=STEPS[idx]
        pic=screen(self.last_frame)
        r=self.micom.radio
        if self.touch_seen is None:
            # Opening the current station via Home is a display request only.
            # Exercise a separate FM1 key before checking radio selection.
            if not (station(pic,self.dial) and matches(pic,'fm1')):return
            assert self.controls.empty() and not r.selected and r.band==129 and r.frequencies[129]==94500
            assert not self.micom.held_sources and not self.micom.rear_view_active
            self.report_key('opened')
            self.touch_seen=now
            self.controls.put(('radio-band',129))
            return
        if not (self.controls.empty() and r.selected and r.band==band and
                r.frequencies[r.band]==khz and matches(pic,body) and
                (body!='fm1' or station(pic,self.dial))):
            self.stable=None
            return
        if self.stable is None:
            self.stable=now
        if now-self.stable<32768:return
        self.report_key(key)
        self.records.append(dict(name=key,first=self.stable,tick=now,band=r.band,khz=r.frequencies[r.band],selected=r.selected))
        self.stable=None
        assert not self.micom.held_sources and not self.micom.rear_view_active
        if idx+1<len(STEPS):
            self.controls.put(('radio-band',STEPS[idx+1][2]))
        else:
            # Require the original FM1-to-map confirmation on the next frame.
            self.fm_seen=self.records[-1]['first']

    def route_end(self):
        result=super().route_end()
        result['bands129']=self.records
        return result


def check(n):
    folder=ROOT/(TAG+n)
    proof=audit(pc63=n,bands=True)
    data=json.loads((folder/'closed89.json').read_bytes())
    records=data['navi']['bands129']
    times={e['name']:e['tick'] for e in proof['events']}
    previous=times['opened']
    assert len(records)==4 and times['home-aa']-times['home-fm']<=16*32768
    assert matches(frame(folder,'opened'),'fm1')
    for (name,body,band,khz),r in zip(STEPS,records,strict=True):
        assert (r['name'],r['band'],r['khz'],r['tick'])==(name,band,khz,times[name])
        assert r['selected'] and r['first']>previous and r['tick']-r['first']>=32768
        assert matches(frame(folder,name),body)
        r['first_ms']=round((r['first']-previous)*1000/32768,3)
        previous=r['tick']
    assert len(data['surfaces'])==42 and all(x['ok'] for x in data['surfaces'])
    wire=summarize(data)
    assert wire['video']['count']==42 and wire['music']['count']==66 and wire['guide']['count']==12
    return dict(**proof,bands=records,ack=121,physical_audio=False)


if __name__=='__main__':
    from check129_bands import Bands as Guest
    action,n=sys.argv[1:]
    if not __debug__ or not n.isascii() or not n.isdecimal():raise ValueError('require numbered isolated trials')
    if action=='run' and not (ROOT/(TAG+n)).exists():
        controls()
        assert sha256(FRESH[0].read_bytes()).hexdigest()==FRESH[1]
        main(TAG+n,'retire','stages',guest=Guest,home=True,renderer=63)
    elif action=='audit':print(json.dumps(check(n),indent=2))
    else:raise ValueError('choose a new trial or inspect existing evidence')
