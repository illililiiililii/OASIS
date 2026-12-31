"""Guide START and first DATA straddling a focus hand-off. Local, authenticated ARM peer."""
import json
from hashlib import sha256
import subprocess
import sys
from unittest.mock import patch

from check188_worker import ROOT,ce
from check_a011_pair import R3,PROJECTION_PIN
from time import perf_counter_ns

from check190_split import Split,BASE,Bench,emu
from check205_arm import checked,candidate


class Crossed(Split):
    released=False
    granted=False
    second=b'\x10\x0a'*320
    third=b'\x40\x09'*320

    def send_video(self,index):
        self.sent=perf_counter_ns()
        if index==1:
            assert self.accepted==[self.guide*6] and self.credits==[6]
            self.service_frame(bytes([128,2]),6)
        if index==3:
            assert not self.wave_opened and not self.wave_slots
            self.service_frame(bytes([0,18,8,4]))
        if index==4:
            assert self.released and not self.granted and not self.wave_opened
            if self.mode!='missing':
                self.service_frame(bytes([128,1,8,13,16,0]),6)
            if self.mode=='ordered':
                self.service_frame(bytes([0,18,8,3]))
            if self.mode=='stop':
                self.service_frame(bytes([128,2]),6)
            data=bytes(10)+self.second
            self.service_frame(data[:-1] if self.mode=='odd' else data,6)
            if self.mode=='twice':
                self.service_frame(data,6)
        if index==6:
            if self.mode=='ordered':
                assert self.granted and self.accepted==[self.guide*6,self.second*6]
            else:
                assert not self.wave_opened and not self.granted and not self.wave_slots
                assert self.credits==[6] and self.accepted==[self.guide*6]
            self.service_frame(bytes([128,2]),6)
            if not self.granted:
                self.service_frame(bytes([0,18,8,3]))
        if index==8:
            assert self.granted
            self.service_frame(bytes([128,1,8,14,16,0]),6)
            self.service_frame(bytes(10)+self.third,6)
        if index==10:
            assert self.accepted[-1]==self.third*6
            self.service_frame(bytes([128,2]),6)
        Bench.send_video(self,index)

    def dispatch_secure(self,ch,flags,msg):
        if not ch and msg==bytes([0,19,8,3,16,0]):
            assert flags==11 and not self.released
            self.released=True
            return
        if not ch and msg==bytes([0,19,8,2,16,0]):
            assert flags==11 and self.released and not self.granted and self.wave_opened
            self.granted=True
            return
        if ch==6 and msg[:2]==bytes([128,4]) and self.credits:
            assert self.granted
            session=13 if self.mode=='ordered' and len(self.credits)==1 else 14
            assert msg==bytes([128,4,8,session,16,1])
            self.credits.append(ch)
            return
        return super().dispatch_secure(ch,flags,msg)


def trial(allocations,dll,creds,ctx,*,prior):
    frames=[f for f,_ in emu.stress_frames(30,12,motion=True)]
    rows={}
    for mode in ('ordered','crossed','odd','missing','stop','twice'):
        g=Crossed(dll,creds,ctx,frames.copy(),False,False)
        g.mode=mode
        g.mount()
        g.attach()
        assert g.run(g.entry,(BASE,0,0))==1
        assert g.authenticated and g.worker_closed and g.exited and g.released
        assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                    g.wave_opened or g.wave_slots or g.handles or g.signals189)
        assert g.projected==g.video_acks==len(g.checks)==len(set(g.checks))
        assert allocations=={(16,62052)}
        rows[mode]=dict(video=g.video_acks,granted=g.granted,retired=g.retired,replied=g.replied,
                        accepted=len(g.accepted),acks=len(g.credits),released=True)
        ok=mode=='ordered' or (mode=='crossed' and not prior)
        expected=[g.guide*6]+[g.second*6]*(mode=='ordered')+[g.third*6]*ok
        assert g.accepted==expected and g.credits==[6]*len(expected)
        assert g.video_acks==(12 if ok else 4)
        assert bool(g.retired)==bool(g.replied)==bool(g.granted)==ok
    return rows


def execute(prior):
    build=ce.build
    def select(*args,**kwargs):
        path=ce.ROOT/'src/ce/ce_aa_projection.c'
        assert path.resolve()==path and ce.ROOT!=ROOT and ce.ROOT.name.startswith('receiver188-')
        if prior:
            src=subprocess.check_output(['git','show','fc511f9d:src/ce/ce_aa_projection.c'],cwd=ROOT)
            assert sha256(src.replace(b'\r\n',b'\n')).hexdigest()==PROJECTION_PIN[R3]
            path.write_bytes(src)
        return build(*args,**kwargs)
    with patch.object(ce,'build',select):
        result=candidate(lambda *a:checked(lambda *b:trial(*b,prior=prior),*a))
    return dict(prior=prior,physical=False,session=result['session'],sizes=result['sizes'],
                controls=result['controls'],usb_cases=len(result['usb_cases']))


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in (['prior'],['current']):
        raise ValueError('one checked receiver comparison required')
    print(json.dumps(execute(sys.argv[1]=='prior'),indent=2))
