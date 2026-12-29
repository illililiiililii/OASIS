"""PC50 home map and radio during real touches on a private, volatile .061 desktop."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from time import monotonic

from PIL import Image

from check92_idle import isolated_desktop,navigation_consent_point,TIMER_HZ,IdleWait
from check92_panel import view,BODY,HEADER

ROOT=Path(__file__).resolve().parents[2]/'Workspace/astra92'
MAP=(0,60,400,394)
FM=(416,95,784,226)
BAR=(0,396,400,480)
MEDIA=(416,80,784,356)
FOOT=(420,374,782,456)
STEPS=('home','touch-next','touch-back','panel-next','panel-back','map','return','pan')


def pixels(im,rect):
    return sha256(im.crop(rect).tobytes()).hexdigest()


def info(guest):
    u=guest.uart.output
    radio=guest.radio
    return dict(enter=u.count(b'I30_HOME enter'),leave=u.count(b'I30_HOME leave'),
                snapshots=u.count(b'I30_HOME radio snapshot received'),band=radio.band,
                khz=radio.frequencies[radio.band],revision=radio.revision,
                reports=radio.status_reports,touches=guest.touch.consumed)


class Survey:
    def __init__(self,folder):
        self.folder=folder
        self.wait=IdleWait(TIMER_HZ)
        self.activity=self.wait.activity
        self.begin=monotonic()
        self.touched=False
        self.records=[]
        self.t0=None
        self.current=None
        self.changed=None
        self.image=None
        self.drag=[]

    def request(self,g,now,tick):
        step=STEPS[len(self.records)]
        self.t0=now
        self.tick=tick
        self.changed=now
        self.changed_ms=None
        self.tuned_ms=None
        self.start=info(g)
        self.activity.set()
        assert g.pointer.empty() and g.controls.empty() and g.held_contact is None
        assert not g.micom.rear_view_active and not g.micom.held_sources
        if step in ('panel-next','panel-back'):
            g.controls.put(('radio-seek',1 if step=='panel-next' else -1))
        if step=='pan':
            # Send successive touchscreen motion through the same queue as the desktop.
            g.pointer.press((254,217),False)
            self.drag=[(tick+int(i*TIMER_HZ*.085),(254-i*12,217+i*4)) for i in range(1,10)]
        elif step!='home' and not step.startswith('panel-'):
            point={'touch-next':(714,315),'touch-back':(481,315),'map':(200,438),'return':(142,34)}[step]
            g.pointer.press(point,False)
            g.pointer.release(point)
        print('split92 start',step,tick,flush=True)

    def finish(self,g,reason):
        assert not self.drag
        data=dict(result=reason,ready_s=round(self.ready-self.begin,3),records=self.records)
        with (self.folder/'measurements.json').open('x') as dst:
            json.dump(data,dst,indent=2,allow_nan=False)
        g.closing.set()

    def after_poll(self,g):
        now=monotonic()
        if now-self.begin>840:
            raise TimeoutError('offline split survey expired')
        assert g.phone_port.phone is None and not g.phone_port.request.is_set()
        assert not g.phone_port.controller.connected
        if not self.touched and g.prompt:
            target=navigation_consent_point(g.display,g.uart.output)
            if target:
                g.pointer.press(target,False)
                g.pointer.release(target)
                self.touched=True
        if g.closing.is_set() or not g.navigation_ready:
            return
        tick=g.clock_ticks()
        if self.t0 is None:
            assert self.touched
            self.ready=now
            self.request(g,now,tick)
        elapsed=now-self.t0
        step=STEPS[len(self.records)]
        if self.drag and tick>=self.drag[0][0]:
            _,point=self.drag.pop(0)
            g.pointer.move(point)
            if not self.drag:
                g.pointer.release(point)
        if self.tuned_ms is None and g.radio.frequencies[g.radio.band]!=self.start['khz']:
            self.tuned_ms=round(elapsed*1000,3)
        if g.last_frame is not None and g.last_frame is not self.current:
            self.current=g.last_frame
            self.changed=now
            if self.changed_ms is None:
                self.changed_ms=round(elapsed*1000,3)
        if elapsed>85:
            raise TimeoutError(('panel still busy',step))
        if not self.current or self.drag or not g.controls.empty() or not g.pointer.empty() or g.held_contact is not None:
            return
        if (elapsed<(15 if step=='home' else 9) or now-self.changed<.85 or
                (tick-self.tick)/TIMER_HZ < (42 if step=='home' else 12) or
                (step=='home' and view(self.current)!='home')):
            self.wait.after_poll(g)
            return
        with Image.open(BytesIO(self.current)) as src:
            im=src.convert('RGB')
        assert im.size==(800,480)
        im.save(self.folder/(step+'.png'))
        record=dict(step=step,before=self.start,after=info(g),change_ms=self.changed_ms,
                    tuned_ms=self.tuned_ms,duration=round(elapsed,3),view=view(self.current),
                    map=pixels(im,MAP),fm=pixels(im,FM),bar=pixels(im,BAR),media=pixels(im,MEDIA),
                    foot=pixels(im,FOOT),frame=sha256(self.current).hexdigest())
        self.records.append(record)
        print('split92',step,record['after'],record['view'],flush=True)
        first=self.records[0]
        if step=='map':
            if record['view']!='position' or record['after']['leave']!=1:
                return self.finish(g,'unexpected full map')
        elif step!='pan' and (record['bar']!=first['bar'] or record['foot']!=first['foot'] or
                              record['after']['enter']-record['after']['leave']!=1):
            return self.finish(g,'lost home')
        if len(self.records)==len(STEPS):
            return self.finish(g,'sequence recorded')
        self.request(g,monotonic(),g.clock_ticks())


def verify(folder):
    if not __debug__:
        raise ValueError('assertions required')
    data=json.loads((folder/'measurements.json').read_bytes())
    rows=data['records']
    assert data['result']=='sequence recorded' and tuple(r['step'] for r in rows)==STEPS
    home=rows[0]
    upper='57e1eb20e035dff5969e2b4fa273bfb497e745c21dbadc155b676226980e9639'
    for i,r in enumerate(rows):
        with Image.open(folder/(r['step']+'.png')) as im:
            assert im.mode=='RGB' and im.size==(800,480)
            frame=HEADER+im.tobytes()
            assert sha256(frame).hexdigest()==r['frame'] and view(frame)==r['view']
            for key,box in zip(('map','fm','bar','media','foot'),(MAP,FM,BAR,MEDIA,FOOT),strict=True):
                assert pixels(im,box)==r[key]
        after=r['after']
        if i:
            assert rows[i-1]['after']==r['before']
        assert after['band']==129 and after['khz']==(101100 if i in (1,3) else 94500)
        assert after['revision']==min(i,4) and after['reports']==1+min(i,4)
        assert after['snapshots']==1+min(i,4)+(i>=6)
        assert after['enter']==1+(i>=6) and after['leave']==(i>=5)
        assert (after['touches']>r['before']['touches'])==(i in (1,2,5,6,7))
        assert (r['tuned_ms'] is not None)==(1<=i<=4)
        if i==5:
            assert r['view']=='position' and r['map']!=home['map']
            continue
        assert sha256(frame[len(HEADER)+80*2400:]).hexdigest()==(upper if i in (1,3) else BODY['home'])
        assert all(r[k]==home[k] for k in ('map','bar','foot'))
        assert r['media']==rows[1 if i in (1,3) else 0]['media'] and r['fm']==rows[1 if i in (1,3) else 0]['fm']
    assert rows[0]['fm']!=rows[1]['fm']
    return data


def run(n):
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('new numbered private COW required')
    folder=ROOT/('split'+n)
    folder.mkdir(exist_ok=False)
    isolated_desktop('bt-guide',folder,Survey(folder))
    verify(folder)


if __name__=='__main__':
    run(*sys.argv[1:])
