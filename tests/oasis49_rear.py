"""Virtual phone. Inject CE camera ownership changes at ARM instruction boundaries."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import json
import sys
from unicorn import UC_HOOK_CODE
from oasis48_pipeline import Current, BASE, DEPS, run
from oasis36_continuous import Bench

MUSIC=b'\x20\x4e\xe0\xb1'*960
GUIDE=b'\x70\x17'*320
MIX=b'\xf8\x2a\xe8\x03'*960


class Switch(Current):
    def prepare(self,point):
        self.mode=point
        self.music,self.guide=MUSIC,GUIDE
        self.user_exit,self.slot_count=True,4
        self.checks,self.ack_ms=[],[]
        self.armed=False
        self.counts=Counter()
        self.transitions=[]
        self.hidden_writes=0
        self.mount()
        if point!='between':
            address=self.base+self.rvas[point]
            self.cpu.hook_add(UC_HOOK_CODE,self.trigger,begin=address,end=address)

    def trigger(self,*_):
        if self.armed:
            self.armed=False
            self.camera_active=True
            self.counts['rear']+=1

    def send_video(self,index):
        self.sent=perf_counter_ns()
        if index in (2,4,6,8,10):
            self.armed=True
            if self.mode=='between':self.trigger()
            self.service_frame(bytes(10)+MUSIC,4)
            self.service_frame(bytes(10)+GUIDE,6)
            # The phone has already queued one regular picture behind the PCM.
            Bench.send_video(self,index)
        else:
            Bench.send_video(self,index)

    def video_reply(self,flags,msg):
        if self.started_video and msg[:2]==b'\x80\x08' and msg[5]:
            assert msg[5]==1
            self.transitions.append(msg[3])
            return
        if self.camera_active and msg[:2]==b'\x80\x04':
            assert not self.wave_opened
            self.camera_active=False
            for ch in (4,6):self.service_frame(bytes([128,2]),ch)
            self.service_frame(bytes([0,18,8,1]))
            for ch in (4,6):self.service_frame(bytes([128,1,8,ch+6,16,0]),ch)
            self.service_frame(bytes(10)+MUSIC,4)
            self.service_frame(bytes(10)+GUIDE,6)
        super().video_reply(flags,msg)

    def dispatch_secure(self,ch,flags,msg):
        if self.started_video and ch==0 and msg[:2]==b'\0\x13':
            if msg==bytes([0,19,8,3,16,1]):self.counts['loss']+=1
            elif msg==bytes([0,19,8,6,16,0]):self.counts['gain']+=1
            else:raise AssertionError(msg)
            return
        return super().dispatch_secure(ch,flags,msg)

    def waveOutWrite(self,*args):
        if self.camera_active:self.hidden_writes+=1
        return super().waveOutWrite(*args)

    def waveOutClose(self,*args):
        self.counts['closed']+=1
        return super().waveOutClose(*args)


def trial(dll,creds,ctx,frames):
    for point in ('receive_shared_audio','send_shared_audio_credit','write_shared_audio','between'):
        g=Switch(dll,creds,ctx,frames.copy(),False,False)
        g.prepare(point)
        try:
            g.attach()
        finally:
            print(json.dumps(dict(point=point,counts=g.counts,focus=g.transitions,video=g.projected,
              ack=g.video_acks,hidden_writes=g.hidden_writes,credits=len(g.credits),
              mix=g.accepted.count(MIX),goodbye=g.replied,live=len(g.allocations),
              failures=[s for s in g.debug if 'rejected' in s or 'failed' in s or 'cleanup' in s][-4:])),flush=True)
        assert g.run(g.entry,(BASE,0,0))==1
        assert not g.reserved and not g.loaded and not g.allocations and not g.hidden_writes
        if '--baseline' not in sys.argv:
            assert g.counts==dict(rear=5,loss=5,gain=5,closed=6)
            assert g.transitions==[2,1]*5
            assert g.authenticated and g.replied and g.retired and not g.wave_opened
            assert g.projected==7 and g.video_acks==12 and g.accepted.count(MIX)==6


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with TemporaryDirectory(prefix='rear49-') as tmp:
        run(Path(tmp),DEPS,True,candidate=trial,dev48='--baseline' in sys.argv,dev49='--baseline' not in sys.argv)
