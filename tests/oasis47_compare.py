"""Alternating ARM model runs, same synthetic enrollment, voice + music onset and ping per frame."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from emulate_ce_usb import TlsUsbClient
from oasis35_identity import build_enrolled
from oasis47_video import Phone,run,BASE

DEPS=Path(os.environ['LOCALAPPDATA'])/'i30-gd13my/aare-build'


class Meter(Phone):
    def StretchDIBits(self,dc,x,y,width,*_):
        # Same one-pixel CE fixture in each arm, without CRC timing.
        return TlsUsbClient.StretchDIBits(self,dc,x,y,width)

    def SendMessageTimeout(self,*args):
        index=self.gesture_index
        rc=super().SendMessageTimeout(*args)
        if index!=self.gesture_index:self.sampled.append(perf_counter_ns())
        return rc

    def dispatch_secure(self,ch,flags,msg):
        now=perf_counter_ns()
        i=len(self.touch_reports)
        n=len(self.control_order)
        rc=super().dispatch_secure(ch,flags,msg)
        if len(self.touch_reports)>i:self.touch.append((now-self.sampled[i])/1e6)
        if len(self.control_order)>n:self.ping.append((now-self.sent)/1e6)
        return rc


def compare(dll,creds,ctx,frames):
    folder=dll.parent.parent
    baseline=build_enrolled(folder,DEPS,folder/'service.json',True,True)
    for mode in ('baseline','dev47','dev47','baseline'):
        old=mode=='baseline'
        g=Meter(baseline if old else dll,creds,ctx,frames.copy(),False,False)
        g.user_exit,g.slot_count,g.mode=True,4,mode
        g.focus_probe=True
        g.ack_ms,g.touch,g.sampled,g.ping=[],[],[],[]
        g.music,g.guide=b'\x20\x4e\xe0\xb1'*960,b'\x70\x17'*320
        if not old:g.mount()
        g.attach()
        if not old:assert g.run(g.entry,(BASE,0,0))==1
        assert g.authenticated and g.replied and g.retired and not g.allocations and not g.loaded
        assert g.control_order==[(i,i) for i in range(12)]
        assert g.video_acks==g.projected==len(g.ack_ms)==12
        assert g.accepted[0]==b'\xf8\x2a\xe8\x03'*960
        assert [e[:3] for e in g.touch_reports]==list(g.gesture)
        assert any('O47 scalar ready' in s for s in g.debug)!=old
        record={'mode':mode,'peak':g.peak_bytes,'pcm_blocks':len(g.accepted)}
        for k,a in [('ack',g.ack_ms),('ping',g.ping),('touch',g.touch)]:
            record[k]=[round(x,3) for x in a]
        print(json.dumps(record),flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with TemporaryDirectory(prefix='oasis47-') as tmp:
        run(Path(tmp),DEPS,True,candidate=compare)
