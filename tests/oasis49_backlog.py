"""Retired-stream stress. Model buffered arrivals, not live Samsung throughput."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R6
from oasis49_observe import DISPATCH
from oasis49_rear import Switch, Bench, BASE, DEPS, MIX, run


class Backlog(Switch):
    def send_video(self,index):
        self.sent=perf_counter_ns()
        if index==2:
            self.armed=True
            pcm=b'\x34\x12\x78\x56'*2048
            self.before=len(self.credits)
            for n in range(1,406):
                stamp=((n-1)*2048*1000000//48000).to_bytes(8,'big')
                self.service_frame(bytes(2)+stamp+pcm,4)
                if n%45==0:
                    self.service_frame(bytes([0,11,8,n//45]))
        Bench.send_video(self,index)

    def arrived(self,cpu,*_):
        if (cpu.reg_read(UC_ARM_REG_R3)==4 and cpu.reg_read(UC_ARM_REG_R4)==0
                and cpu.reg_read(UC_ARM_REG_R6)==8202):
            self.arrivals+=1

    def dispatch_secure(self,ch,flags,msg):
        if ch==0 and msg[:2]==b'\x00\x0c' and self.started_video:
            assert msg==bytes([0,12,8,len(self.progress)+1])
            assert self.camera_active and len(self.credits)==self.before
            self.progress.append(self.arrivals)
            return
        return super().dispatch_secure(ch,flags,msg)


def trial(dll,creds,ctx,frames):
    g=Backlog(dll,creds,ctx,frames.copy(),False,False)
    g.prepare('receive_shared_audio')
    # Count each complete authenticated message at the projection dispatcher.
    # late_audio can validate the first in-flight packet twice on focus loss.
    start=g.rvas['i30_projection_video']
    code=g.pe.get_data(start,4096)
    assert code.count(DISPATCH)==1
    site=g.base+start+code.index(DISPATCH)+len(DISPATCH)
    g.cpu.hook_add(UC_HOOK_CODE,g.arrived,begin=site,end=site)
    g.arrivals=0
    g.progress=[]
    try:
        g.attach()
    finally:
        print(json.dumps(dict(arrivals=g.arrivals,progress=g.progress,hidden=g.hidden_writes,
              video=g.projected,ack=g.video_acks,focus=g.transitions,counts=g.counts,
              credits=g.credits,mix=g.accepted.count(MIX),goodbye=g.replied,
              peak=g.peak_total,live=len(g.allocations))),flush=True)
    assert g.run(g.entry,(BASE,0,0))==1
    assert g.progress==list(range(45,406,45)) and g.arrivals==405
    assert g.authenticated and g.retired and g.replied
    assert g.transitions==[2,1] and g.projected==11 and g.video_acks==12
    assert not g.hidden_writes and g.accepted.count(MIX)==2
    assert g.credits==[4,6,4,6]
    assert not g.loaded and not g.reserved and not g.allocations
    assert not g.wave_opened and not g.wave_slots and all(h[2] for h in g.handles.values())


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with TemporaryDirectory(prefix='backlog49-') as tmp:
        run(Path(tmp),DEPS,True,candidate=trial,dev49=True)
