"""Read-only PC52 visit on an isolated .061 desktop. No phone or user state."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from time import monotonic

from PIL import Image
from check92_idle import isolated_desktop,navigation_consent_point,TIMER_HZ,IdleWait
from check92_panel import BODY,HEADER

ROOT=Path(__file__).resolve().parents[2]/'Workspace/astra92'
# Unmodified native menu bodies from compare87station and the PC50 reference.
REFERENCE=dict(BODY,
    setting='6ced9afcf80edc76c4fec27d876a014742761c8fb565943975614183e9d46f60',
    other='187062873ec8f07d61630514c6b856a397c07463350957e1aa243d4036d5dfe7',
    other4='40ddc0dcfb9d3a63c75d1beea1e646c900c876d06e6799f9632fae71852ef7e9',
    start='4264bebd42528d18ddee3f7d85af0fe918e0705c851bbaa3c0822fe01f5c1f84',
    connection='90c403417c8f400fc75bedef8e519ac12a794fed73747b4ee0fc28afbd318ae9')
# Fixed no-phone run only. A different memory value requires separate review.
NEW=dict(info='34e9c2e0365d30e3b49e4583243cbc3e278661df949b21a4476e8c9c871047a0',
         status='f4cbc439dcadd1bde7ac8b994553560b3e4bef6342c15dc484cb890b90c98837')


def screen_key(tag):
    return {'connection-tab':'start','exit':'other4','readonly':'status'}.get(tag,tag.split('-')[0])


BACK=(703,32)
LAST=(642,433)
VISIT=(('home',None),('menu','menu'),('setting',(400,135)),('other',(673,103)),
       ('other4',(69,437)),('start',(602,247)),('connection',LAST),('info',LAST),
       ('status',LAST),('readonly',(634,308)),('info-back',BACK),
       ('status-return',LAST),('connection-tab',(116,107)),
       ('connection-back',LAST),('info-return',LAST),('status-final',LAST),
       ('info-final',BACK),('connection-final',BACK),('start-back',BACK),
       ('exit',BACK))


class Visit:
    def __init__(self,folder):
        self.folder=folder
        self.wait=IdleWait(TIMER_HZ)
        self.activity=self.wait.activity
        self.begin=monotonic()
        self.consent=False
        self.log=[]
        self.frame=self.time=None
        self.ref=REFERENCE|NEW

    def enter(self,g,now):
        self.time=self.change=now
        self.tick=g.clock_ticks()
        self.count=g.touch.consumed
        self.activity.set()
        tag,target=VISIT[len(self.log)]
        assert g.pointer.empty() and g.controls.empty() and not g.menu_button.is_set()
        assert not g.micom.rear_view_active and not g.micom.held_sources
        if target=='menu':
            g.menu_button.set()
        elif target:
            g.pointer.press(target,False)
            g.pointer.release(target)
        print('status92 visit',tag,flush=True)

    def after_poll(self,g):
        now=monotonic()
        if now-self.begin>1100:
            raise TimeoutError('private desktop timeout')
        assert g.phone_port.phone is None and not g.phone_port.request.is_set()
        assert not g.phone_port.controller.connected
        if not self.consent and g.prompt:
            target=navigation_consent_point(g.display,g.uart.output)
            if target:
                g.pointer.press(target,False)
                g.pointer.release(target)
                self.consent=True
        if g.closing.is_set() or not g.navigation_ready:
            return
        if self.time is None:
            assert self.consent
            self.ready=round(now-self.begin,3)
            self.enter(g,now)
            return
        tag,target=VISIT[len(self.log)]
        elapsed=now-self.time
        if elapsed>86:
            raise TimeoutError(tag)
        if self.frame is not g.last_frame:
            self.change=now
            self.frame=g.last_frame
        if (not self.frame or elapsed<(15 if tag=='home' else 9) or now-self.change<.8 or
                (g.clock_ticks()-self.tick)/TIMER_HZ<(42 if tag=='home' else 12) or
                g.menu_button.is_set() or g.menu_sent is not None or not g.pointer.empty()
                or g.held_contact is not None):
            self.wait.after_poll(g)
            return
        assert self.frame.startswith(HEADER) and len(self.frame)==1152015
        digest=sha256(self.frame[len(HEADER)+80*2400:]).hexdigest()
        key=screen_key(tag)
        if digest!=self.ref.get(key,digest) and elapsed<30:
            self.wait.after_poll(g)
            return
        with Image.open(BytesIO(self.frame)) as im:
            im.save(self.folder/(tag+'.png'))
        entry=dict(tag=tag,duration_s=round(elapsed,3),body=digest,
                   touch_delta=g.touch.consumed-self.count,frame=sha256(self.frame).hexdigest())
        self.log.append(entry)
        print('status92 observed',tag,digest,entry['touch_delta'],flush=True)
        if isinstance(target,tuple):
            assert entry['touch_delta']>0
        if self.ref[key]!=digest or len(self.log)==len(VISIT):
            ok=self.ref[key]==digest and len(self.log)==len(VISIT)
            with (self.folder/'measurements.json').open('x') as f:
                json.dump(dict(ready_s=self.ready,complete=ok,visits=self.log),f,indent=2)
            g.closing.set()
            return
        self.enter(g,monotonic())


def verify(folder):
    if not __debug__:
        raise ValueError('checks required')
    data=json.loads((folder/'measurements.json').read_bytes())
    assert data['complete'] and len(data['visits'])==len(VISIT)
    for (tag,target),entry in zip(VISIT,data['visits'],strict=True):
        assert entry['tag']==tag and entry['touch_delta']==(7 if isinstance(target,tuple) else 0)
        with Image.open(folder/(tag+'.png')) as im:
            assert im.mode=='RGB' and im.size==(800,480)
            raw=im.tobytes()
        assert sha256(HEADER+raw).hexdigest()==entry['frame']
        assert sha256(raw[80*2400:]).hexdigest()==entry['body']==(REFERENCE|NEW)[screen_key(tag)]
    shots={item['tag']:item['frame'] for item in data['visits']}
    for group in (('status','readonly','status-return','status-final'),
                  ('info','info-back','info-return','info-final'),
                  ('start','connection-tab','start-back'),('other4','exit'),
                  ('connection','connection-back','connection-final')):
        assert len({shots[target] for target in group})==1
    return data


def run(n):
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('new private COW required')
    folder=ROOT/('status'+n)
    folder.mkdir(exist_ok=False)
    isolated_desktop('bt-status',folder,Visit(folder))
    verify(folder)


if __name__=='__main__':
    run(*sys.argv[1:])
