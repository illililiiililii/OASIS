"""Deliver video AUs between Samsung-sized music messages on the ARM model."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
from oasis49_music import MusicRun, Bench, BASE, DEPS, run


class Interleaved(MusicRun):
    def send_video(self,index):
        if self.active:
            self.ack_positions.append([index,self.sent,self.writes])
            return  # Next credit is held on the peer until the scheduled AU.
        super().send_video(index)

    def more(self):
        super().more()
        if self.sent in (45,90,135,180,225,270,315,360):
            index=8+self.sent//45
            assert self.video_acks==index
            Bench.send_video(self,index)

    def next_video(self):
        assert self.video_acks==17
        Bench.send_video(self,17)


def trial(dll,creds,ctx,frames):
    g=Interleaved(dll,creds,ctx,frames+frames[:6],False,False)
    g.mode='interleaved'
    g.stall=g.fragment=False
    g.checks,g.progress,g.ack_positions=[],[],[]
    g.plan(2,True)
    g.mount()
    try:
        g.attach()
    finally:
        print(json.dumps(dict(sent=g.sent,writes=g.writes,pings=g.progress,video=g.projected,
                releases=g.ack_positions,crc=g.checks,loss=g.loss,goodbye=g.replied)),flush=True)
    assert g.run(g.entry,(BASE,0,0))==1
    assert g.authenticated and g.replied and g.retired and g.video_acks==g.projected==18
    assert g.writes==864 and g.credits[12:]==[4]*405 and not g.samples
    assert len(g.progress)==9 and len(g.ack_positions)==8 and not g.loss
    assert [e[:3] for e in g.touch_reports]==list(g.gesture)
    assert not g.loaded and not g.reserved and not g.allocations and not g.wave_slots
    assert all(h[2] for h in g.handles.values())


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with TemporaryDirectory(prefix='mux49-') as tmp:
        run(Path(tmp),DEPS,True,candidate=trial,dev48='--baseline' in sys.argv,dev49='--baseline' not in sys.argv)
