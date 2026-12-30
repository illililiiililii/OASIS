"""PC52 .061 media observations. Private COW, no caller's window, phone or speaker."""
from hashlib import sha256
from io import BytesIO
import json
import os
import sys
from time import monotonic
from unittest.mock import patch

from PIL import Image
from check92_idle import isolated_desktop,navigation_consent_point,TIMER_HZ,IdleWait
from check92_panel import EVENTS,HEADER,view
from check92_split import ROOT,info


STEPS=(('home',None),('fm1',('radio-band',129)),('fm2',('radio-band',130)),
       ('position','position'),('fm2-current','current-av'),('am',('radio-band',113)),
       ('dmb','dmb'),('position2','position'),('dmb-current','current-av'),
       ('fm1-back',('radio-band',129)),('position3','position'),('fm1-current','current-av'))


class Media:
    def __init__(self,folder,rf,observe,*,guide='ready95'):
        self.profile='PC52 '+guide
        self.observe=observe
        self.folder=folder
        self.rf=rf
        self.wait=IdleWait(TIMER_HZ)
        self.activity=self.wait.activity
        self.started=monotonic()
        self.consent=False
        self.rows=[]
        self.start=None

    def enter(self,g,now):
        name,action=STEPS[len(self.rows)]
        self.start=now
        self.changed=now
        self.frame=g.last_frame
        self.tick=g.clock_ticks()
        self.snapshot=0
        self.bytes=g.card.bytes_read
        self.serial=len(g.uart.output)
        self.row=dict(name=name,action=action,before=info(g),updates=0)
        assert not g.micom.held_sources and not g.micom.rear_view_active
        assert g.pointer.empty() and g.held_contact is None and g.controls.empty()
        self.activity.set()
        if action=='dmb':
            g.controls.put(('dmb',True))
            g.controls.put(('dmb',False))
        elif action:
            g.controls.put(action)
        print('av95 begin',name,flush=True)

    def after_poll(self,g):
        now=monotonic()
        if now-self.started>1100:
            raise TimeoutError('private media desktop')
        assert g.phone_port.phone is None and not g.phone_port.request.is_set()
        assert not g.phone_port.controller.connected
        if not self.consent and g.prompt:
            contact=navigation_consent_point(g.display,g.uart.output)
            if contact:
                g.pointer.press(contact,False)
                g.pointer.release(contact)
                self.consent=True
        if g.closing.is_set() or not g.navigation_ready:
            return
        if self.start is None:
            assert self.consent
            self.ready=round(now-self.started,3)
            self.enter(g,now)
            return
        row=self.row
        elapsed=now-self.start
        tick=g.clock_ticks()-self.tick
        stamp=[round(elapsed*1000,3),tick]
        if g.controls.empty() and not g.micom.held_sources:
            row.setdefault('dispatched',stamp)
            if not g.micom.uart.input:
                row.setdefault('drained',stamp)
        if self.observe and (g.last_frame is not self.frame or elapsed>=self.snapshot):
            self.snapshot=elapsed+1
            activity=g.uart.output[self.serial:]
            trace=dict(when=stamp,read=g.card.bytes_read-self.bytes,
                       events=[activity.count(token)for token in EVENTS],
                       messages=len(activity),sequence=g.micom.sequence,dma=g.dma.dmb_transfers,
                       tuner=[d.lock_requests for d in g.dmb.values()])
            if g.last_frame is not self.frame:
                trace['body']=sha256(g.last_frame[len(HEADER)+80*2400:]).hexdigest()
            row.setdefault('samples',[]).append(trace)
            if row['name']=='dmb':
                print('dmb95',json.dumps(trace),flush=True)
        if g.last_frame is not self.frame:
            self.frame=g.last_frame
            self.changed=now
            row['updates']+=1
            row.setdefault('first_change',stamp)
            row['last_change']=stamp
        if elapsed>85:
            raise TimeoutError(row)
        first=row['name']=='home'
        dwell=15 if first else 9
        if self.observe and row['name']=='dmb':
            dwell=67
        if (not self.frame or elapsed<dwell or tick<(42 if first else 12)*TIMER_HZ
                or 'drained' not in row or now-self.changed<.85 or first and view(self.frame)!='home'):
            self.wait.after_poll(g)
            return
        assert self.frame.startswith(HEADER) and len(self.frame)==1152015
        with Image.open(BytesIO(self.frame)) as image:
            assert image.mode=='RGB' and image.size==(800,480)
            image.save(self.folder/(row['name']+'.png'))
        receivers=[]
        for tuner in g.dmb.values():
            assert tuner.present is self.rf and tuner.signal is not self.rf
            assert not tuner.locked and not tuner.streaming and not tuner.transport_bytes
            receivers.append(dict(present=tuner.present,signal=tuner.signal,requests=tuner.lock_requests,
                                  reads=tuner.last_accesses['read'],writes=tuner.last_accesses['write']))
        row.update(after=info(g),selected=g.radio.selected,tuners=receivers,
                   elapsed=round(elapsed,4),ce_rate=round(tick/TIMER_HZ/elapsed,5),
                   frame=sha256(self.frame).hexdigest(),body=sha256(self.frame[15+80*2400:]).hexdigest(),
                   reference=view(self.frame))
        self.rows.append(row)
        print('av95 observed',json.dumps(row),flush=True)
        if len(self.rows)==len(STEPS):
            with (self.folder/'record.json').open('x') as f:
                json.dump(dict(phone=False,profile=self.profile,ready_s=self.ready,rows=self.rows),f,indent=2)
            g.closing.set()
        else:
            self.enter(g,monotonic())


def run(number,mode='rf',*,media=False,guide='ready95'):
    if guide!='ready95' and (guide not in ('returned96','media96') or media or mode!='rf'):
        raise ValueError('independent returned96 control required')
    if not __debug__ or not number.isascii() or not number.isdecimal():
        raise ValueError('new isolated study required')
    if mode not in ('absent','rf','watch'):
        raise ValueError('select tuner condition')
    rf=mode=='rf'
    folder=ROOT/('av95-'+number)
    folder.mkdir(exist_ok=False)
    with patch.dict(os.environ,OASIS_PC52_GUIDE=guide,
                    OASIS_PC52_REAR='media95' if media else '',OASIS_PC52_PLANES='',
                    OASIS_PC52_SCAN='',OASIS_PC52_PRESENT='event'):
        from view_gd13my import WindowedRun
        init=WindowedRun.__init__
        def prepare(g,*args,**kwargs):
            assert not kwargs.get('dmb_rf_only') and kwargs['dmb_connected'] is False
            return init(g,*args,**(kwargs|dict(dmb_rf_only=rf)))
        with patch.object(WindowedRun,'__init__',prepare):
            isolated_desktop('bt-status',folder,Media(folder,rf,mode=='watch',guide=guide))
    assert (folder/'record.json').is_file()


if __name__=='__main__':
    run(*sys.argv[1:])
