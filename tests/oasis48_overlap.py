"""Peer schedules audio behind each AU but ahead of its control ping and video credit."""
from collections import deque
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import json
from oasis36_continuous import Continuous,Bench
from oasis48_pipeline import Current,BASE,DEPS,run
from oasis48_pressure import gop
from oasis47_video import ping_id


class Overlap(Current):
    pair=Continuous.pair

    def send_video(self,index):
        if index==self.gap_at:self.ms+=40
        self.sent=perf_counter_ns()
        self.focus_probe=False
        Bench.send_video(self,index)
        self.focus_probe=True
        if index:
            assert len(self.credits)==index*2
            self.pair()
            self.service_frame(bytes(10)+self.music,4)
            self.service_frame(bytes(10)+self.guide,6)
        self.service_frame(bytes([0,11,8])+ping_id(index))

    def dispatch_secure(self,ch,flags,msg):
        if self.started_video and ch==0 and msg[:2]==bytes([0,12]):
            self.timeline.append([self.video_acks,len(self.credits),self.blocks])
        return super().dispatch_secure(ch,flags,msg)

    def waveOutWrite(self,*args):
        rc=super().waveOutWrite(*args)
        actual=self.accepted.pop()
        if not any(actual):
            self.gaps.append((self.video_acks,self.ms,len(self.credits),len(self.pending)))
            return rc
        expected=self.samples.popleft()
        assert actual==expected,(self.blocks,actual[:8],expected[:8])
        self.blocks+=1
        return rc


class Paced(Overlap):
    def GetTickCount(self,*args):
        for header,(when,_) in list(self.ring.items()):
            if self.ms>=when:
                self.put(header+16,3)
                del self.ring[header]
        return super().GetTickCount(*args)

    def waveOutWrite(self,dev,header,*args):
        before=self.blocks
        assert header not in self.ring
        rc=super().waveOutWrite(dev,header,*args)
        self.tail=max(self.ms,self.tail)+20
        real=self.blocks!=before
        self.put(header+16,18)
        self.ring[header]=(self.tail,real)
        if real:self.lead.append(self.tail-self.ms-20)
        return rc

    def waveOutReset(self,*args):
        self.GetTickCount()
        self.reset_blocks+=sum(real for _,real in self.ring.values())
        for header in self.ring:self.put(header+16,3)
        self.ring.clear()
        return super().waveOutReset(*args)


class Gap(Paced): pass


def measure(dll,creds,ctx,cls,cycles=10):
    stream=gop()*(2 if cls==Gap else cycles)
    total=len(stream)
    g=cls(dll,creds,ctx,stream,False,False)
    g.mode,g.user_exit,g.slot_count='overlap',True,4
    g.gap_at=12 if cls==Gap else None
    g.focus_probe=True
    g.fps=50  # one 20ms sample pair per owner interval, not a hardware rate
    g.checks,g.ack_ms,g.timeline=[],[],[]
    g.pairs=g.blocks=0
    g.gaps=[]
    g.ring,g.tail,g.lead,g.reset_blocks={},0,[],0
    g.durations=(20,20,20)
    g.samples=deque()
    g.pair()
    snapshots=[]
    def sample(n):
        if n%12==0:
            snapshots.append(dict(n=n,active=sum(x[0] for x in g.allocations.values()),
                             committed=g.committed,handles=sum(not h[2] for h in g.handles.values()),
                             wave=len(g.wave_slots),blocks=g.blocks,credits=len(g.credits)))
    g.on_frame=sample
    g.mount()
    try:
        g.attach()
    finally:
        print('status',g.projected,g.video_acks,len(g.credits),g.blocks,len(g.samples),g.timeline[-4:],len(g.gaps),g.gaps[:3],
              [s for s in g.debug if 'O47' in s or 'O48' in s],flush=True)
    assert g.run(g.entry,(BASE,0,0))==1
    assert g.authenticated and g.retired and g.replied
    assert not g.allocations and not g.reserved and not g.loaded
    assert not g.wave_opened and not g.wave_slots and all(h[2] for h in g.handles.values())
    assert g.control_order==[(i,i) for i in range(total)]
    assert g.video_acks==g.projected==g.blocks==total and not g.samples
    assert g.checks==g.checks[:12]*(total//12) and len(g.checks)==total
    assert [e[:3] for e in g.touch_reports]==list(g.gesture)
    assert g.credits==[4,6]*total
    assert len(snapshots)==total//12
    assert all(s['active']==snapshots[-1]['active'] and s['handles']==4 and s['wave']==4 for s in snapshots[1:])
    assert all(s['committed']==snapshots[-1]['committed'] for s in snapshots[1:])
    print(json.dumps(dict(model=cls.__name__,max_lead=max(g.lead,default=None),reset_blocks=g.reset_blocks,
                          samples=snapshots,peak=g.peak_total,gap_silence=len(g.gaps),
                          audio_ack_pairs_before_ping=sum(c==2*(i+1) for i,c,_ in g.timeline),
                          pings_before_video_ack=len(g.control_order))),flush=True)
    if cls==Gap:assert len(g.gaps)==1 and g.gaps[0][0]==g.gap_at
    else:assert not g.gaps and not any(g.lead)


def trial(dll,creds,ctx,frames):
    measure(dll,creds,ctx,Paced)
    measure(dll,creds,ctx,Overlap)
    measure(dll,creds,ctx,Gap)


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with TemporaryDirectory(prefix='overlap48-') as tmp:
        run(Path(tmp),DEPS,True,candidate=trial,dev48=True)
