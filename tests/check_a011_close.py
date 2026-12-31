"""A011. Return to BT music after a guidance channel CLOSE, not just STOP."""
from hashlib import sha256
import json
import subprocess
import sys
from time import perf_counter_ns
from unittest.mock import patch

from check188_worker import ROOT,ce
from check_a011_bt import Return,BASE,emu,Bench,checked,candidate
from check_a011_pair import PROJECTION_PIN,R2


class Channel(Return):
    guide_opening=False
    guide_opened=False
    guide_ready=False
    guide_asked=False
    header=None

    def waveOutWrite(self,*args):
        rc=super().waveOutWrite(*args)
        if self.delayed and len(self.accepted)==1:
            self.header=args[1]
            self.put(self.header+16,19)
        return rc

    def waveOutReset(self,*args):
        assert self.header is None
        return super().waveOutReset(*args)

    def send_video(self,index):
        self.sent=perf_counter_ns()
        if index==1:
            assert self.credits==[6] and self.accepted==[self.guide*6]
            if self.stop:
                self.service_frame(bytes([128,2]),6)
            self.service_frame(bytes([0,9]),6,4)
        if self.delayed and index in (2,3):
            assert self.header and self.wave_opened and self.signals189.get(0x6203)
            self.put(self.header+16,2 if index==2 else 3)
            if index==3:
                self.header=None
        if index==4:
            assert self.resets==1 and not self.wave_opened and not self.wave_slots
            if self.release:
                self.service_frame(bytes([0,18,8,4]))
        if index==5:
            assert self.released==self.release and not self.wave_opened
            self.guide_asked=True
            self.service_frame(bytes([0,18,8,1]))
        if index>=6:
            assert self.granted and bool(self.signals189.get(0x6203))==self.wave_opened
            assert len(self.wave_slots)==16*self.wave_opened
            self.observed.append([index,self.wave_opened,len(self.wave_slots)])
        if index==7 and self.next_guide:
            self.guide_opening=True
            self.service_frame(bytes([0,7,8,0,16,6]),6,4)
        if index==9 and self.next_guide:
            assert self.guide_opened and self.guide_ready
            self.service_frame(bytes([128,1,8,13,16,0]),6)
            self.service_frame(bytes(10)+self.other,6)
        if index==10 and self.next_guide and not self.error:
            assert self.credits==[6,6] and self.accepted[-1]==self.other*6
            self.service_frame(bytes([128,2]),6)
        Bench.send_video(self,index)

    def dispatch_secure(self,ch,flags,msg):
        if not ch and self.guide_asked and msg==bytes([0,19,8,6,16,0]):
            assert flags==11 and not self.granted
            self.granted=True
            return
        if ch==6 and self.guide_opening:
            if msg==bytes([0,8,8,0]):
                assert not self.guide_opened and self.granted
                self.guide_opened=True
                self.service_frame(bytes([128,0,8,1]),6)
                return
            if msg==bytes([128,3,8,2,16,1,26,1,0]):
                assert self.guide_opened and not self.guide_ready
                self.guide_ready=True
                return
        return super().dispatch_secure(ch,flags,msg)


def trial(allocations,dll,creds,ctx,*,prior):
    frames=[f for f,_ in emu.stress_frames(30,12,motion=True)]
    rows=[]
    cases=[(stop,release,again,None) for stop in (False,True)
           for release in (False,True) for again in (False,True)]
    if not prior:
        cases.extend([(False,True,True,'deny'),(True,False,True,'rear')])
    for stop,release,again,error in cases:
        g=Channel(dll,creds,ctx,frames.copy(),False,False)
        g.stop,g.release,g.next_guide,g.error=stop,release,again,error
        g.delayed=not stop
        g.other=b'\x80\x0c'*320
        g.observed=[]
        g.mount()
        try:
            g.attach()
        except Exception:
            print(stop,release,again,error,g.observed,g.credits,g.video_acks,g.debug[-3:],file=sys.stderr)
            raise
        assert g.run(g.entry,(BASE,0,0))==1
        assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
        assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                    g.wave_opened or g.wave_slots or g.handles or g.signals189)
        assert g.released==release and g.granted and set(g.published189)==set(g.names)
        assert g.projected==g.video_acks==len(g.checks)==len(set(g.checks))==len(frames)
        assert allocations=={(16,62052)} and not g.camera_active
        accepted=again and not error
        assert g.accepted==[g.guide*6]+[g.other*6]*accepted and g.credits==[6]*(1+accepted)
        assert g.denied==g.loss==int(bool(error))
        assert g.resets==g.published189.count('OASIS.77.Wave')==1+int(prior or accepted or error=='rear')
        assert [i for i,held,n in g.observed if held]==(
            list(range(6,11 if again else 12)) if prior else [10] if accepted else []),g.observed
        rows.append(dict(stop=stop,release=release,again=again,error=error,delayed=g.delayed,
                         held=[i for i,held,n in g.observed if held],opens=g.resets,
                         loss=g.loss,acks=len(g.credits),pcm=sum(map(len,g.accepted)),
                         video_acks=g.video_acks,resources_released=True))
    return rows


def execute(prior):
    original=ce.build
    def select(*args,**kw):
        path=ce.ROOT/'src/ce/ce_aa_projection.c'
        assert path.resolve()==path and ce.ROOT!=ROOT and ce.ROOT.name.startswith('receiver188-')
        if prior:
            data=subprocess.check_output(['git','show','19fa1b40:src/ce/ce_aa_projection.c'],cwd=ROOT)
            assert sha256(data.replace(b'\r\n',b'\n')).hexdigest()==PROJECTION_PIN[R2]
            path.write_bytes(data)
        return original(*args,**kw)
    with patch.object(ce,'build',select):
        result=candidate(lambda *args:checked(lambda *a:trial(*a,prior=prior),*args))
    return dict(prior=prior,physical=False,session=result['session'],sizes=result['sizes'],
                controls=result['controls'],usb_cases=len(result['usb_cases']))


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in (['prior'],['current']):
        raise ValueError('one checked receiver comparison required')
    print(json.dumps(execute(sys.argv[1]=='prior'),indent=2))
