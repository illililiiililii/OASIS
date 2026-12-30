"""PC63 cold, RF off. Record the known DMB mismatch without counting it as a pass."""
from copy import copy
import json
from hashlib import sha256
from queue import SimpleQueue
import sys

from check95_layers import analyze,corner_pixels
from check129_bands import (FM,Touch46,main,v,screen,station,PARK,RESUME,FRESH,
                            summarize,ROOT,audit,controls,frame,BODIES,matches)

TAG='mtls89renderTuner137'
FAILED_FIRST='1c7633f1bee1d97db4d94dba5a0f0564b0e3bbd130e76bdd034eeb9ed76e2169'
KNOWN_BAD='d85c9530b064f3bdf22af05a30cfe777d0de6b8b2922125388540f088ebc7016'


class Tuner(FM):
    dmb_frames=(BODIES['dmb'],KNOWN_BAD,FAILED_FIRST)

    def route_begin(self):
        super().route_begin()
        assert self.controls is None and self.radio is self.micom.radio and self.dmb_rf_only
        assert self.dmb and all(t.present and not t.signal for t in self.dmb.values())
        self.controls=SimpleQueue()
        self.operator_media=True
        self.records=[]
        self.frozen=None
        self.candidate=None

    def inspect_projection(self):
        if self.stop_reason:return
        if self.phase!='opening-fm' or len(self.records)==4:
            return super().inspect_projection()
        Touch46.inspect_projection(self)
        now=self.clock_ticks()
        p=self.phone_port
        u=self.uart.output
        assert p.tls is self.owner89 and p.sent==p.acks==30 and not p.in_flight
        assert u.count(PARK)==1 and not u.count(RESUME) and p.focus==2
        if now-self.fm_tap>16*v.GUEST_TICKS_PER_SECOND:
            self.stop_reason='tuner-timeout'
            self.report_key('timed-out')
            print('tuner timeout',self.records,flush=True)
            self.closing.set()
            return
        pic=screen(self.last_frame)
        if pic is None or not self.controls.empty():return
        idx=len(self.records)
        name=('opened','fm','dmb','fm-one')[idx]
        radio=self.micom.radio
        body=sha256(pic.crop((0,80,800,480)).tobytes()).hexdigest()
        if idx==2:
            # Return to FM even after the known bad screen. The offline
            # verdict still requires the exact original DMB body.
            seen=body in self.dmb_frames
        else:
            seen=(station(pic,self.dial) and body==BODIES['fm1'] and
                  radio.band==129 and radio.frequencies[129]==94500 and radio.selected==bool(idx))
        if not seen:
            self.candidate=None
            return
        if not self.candidate or self.candidate[0]!=body:self.candidate=(body,now)
        if idx and now-self.candidate[1]<32768:return
        assert not self.micom.held_sources and not self.micom.rear_view_active
        assert all(t.present and not t.signal for t in self.dmb.values())
        if idx==2:
            # Freeze the original scanout for an offline cross-check. No pixel
            # substitution, RF command, or additional memory read in the guest.
            self.frozen=(self.last_frame,copy(self.display),self.display._last_scanout)
        self.report_key(name)
        self.records.append(dict(name=name,body=body,first=self.candidate[1],tick=now,
                            selected=radio.selected,locks=[t.lock_requests for t in self.dmb.values()]))
        self.candidate=None
        if idx==1:
            self.controls.put(('dmb',True))
            self.controls.put(('dmb',False))
        elif idx==3:self.fm_seen=self.records[-1]['first']
        else:self.controls.put(('radio-band',129))

    def route_end(self):
        result=super().route_end()
        result['tuner137']=self.records
        if self.frozen:result['layers137']=analyze(*self.frozen)
        return result


def inspect(n):
    folder=ROOT/(TAG+n)
    proof=audit(pc63=n,tuner=True)
    data=json.loads((folder/'closed89.json').read_bytes())
    records=data['navi']['tuner137']
    times={e['name']:e['tick'] for e in proof['events']}
    assert len(records)==4 and times['home-aa']-times['home-fm']<=16*32768
    previous=times['home-fm']
    for j,r in enumerate(records):
        name=('opened','fm','dmb','fm-one')[j]
        assert name==r['name'] and r['tick']==times[name] and r['first']>previous
        assert not j or r['tick']-r['first']>=32768
        pic=frame(folder,name)
        assert r['body']==sha256(pic.crop((0,80,800,480)).tobytes()).hexdigest()
        if j!=2:assert matches(pic,'fm1')
        r['first_ms']=round((r['first']-previous)*1000/32768,3)
        previous=r['tick']
    assert len(data['surfaces'])==42 and all(x['ok'] for x in data['surfaces'])
    wire=summarize(data)
    assert wire['video']['count']==42 and wire['music']['count']==66 and wire['guide']['count']==12
    ref=data['navi']['layers137']
    assert ref['native_equals_reference'] and len(ref['graphics'])==len(corner_pixels())==48
    assert ref['frame']==next(x['image'] for x in proof['events'] if x['name']=='dmb')
    image=frame(folder,'dmb')
    assert [list(image.getpixel(p)) for p in corner_pixels()]==ref['pixels']
    return dict(**proof,records=records,ack=121,rf_signal=False,physical_audio=False,
                layers=ref,body_pass=matches(image,'dmb'))


def check(n):
    result=inspect(n)
    assert result['body_pass'],('dmb',result['records'][2]['body'])
    return result


if __name__=='__main__':
    from check137_dmb import Tuner as Guest
    action,n=sys.argv[1:]
    if not __debug__ or not n.isascii() or not n.isdecimal():raise ValueError('numbered isolated trials')
    if action=='run' and not (ROOT/(TAG+n)).exists():
        controls()
        assert sha256(FRESH[0].read_bytes()).hexdigest()==FRESH[1]
        main(TAG+n,'retire','stages',guest=Guest,home=True,renderer=63)
    elif action=='audit':print(json.dumps(check(n),indent=2))
    else:raise ValueError('choose a new trial or inspect existing evidence')
