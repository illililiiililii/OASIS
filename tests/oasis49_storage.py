"""Authenticated, fragmented video crossing allocator and scalar packet limits."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
from oasis48_pipeline import Current,BASE,DEPS,run
from oasis48_pressure import gop


class Tracked(Current):
    def video_reply(self,flags,message):
        if self.started_video and message[:2]==b'\x80\x04':
            self.heap.append(sum(t[0] for t in self.allocations.values()))
        return super().video_reply(flags,message)


def trial(dll,creds,ctx,frames):
    packets=gop()
    reference=None
    for mode in ('normal','padded','oversized'):
        stream=packets.copy()
        if mode=='padded':
            for k in (0,1):
                assert len(stream[k])<65536
                stream[k]=stream[k].ljust(65536,b'\0')
        if mode=='oversized':
            # Neither damaged AU fits the scalar codec. P pictures following
            # them cannot be trusted until the second IDR (index 6).
            stream[2:4]=[bytes(524289),bytes(524289)]
        g=Tracked(dll,creds,ctx,stream,False,False)
        g.mode,g.user_exit,g.slot_count=mode,True,4
        g.checks,g.ack_ms,g.heap=[],[],[]
        g.music,g.guide=b'\x20\x4e\xe0\xb1'*960,b'\x70\x17'*320
        g.mount()
        try:
            g.attach()
        finally:
            print(json.dumps(dict(case=mode,requests=g.local_buffer_requests,heap=g.heap,
                  peak=g.peak_total,ack=g.video_acks,crc=g.checks,goodbye=g.replied,
                  idr=sum('IDR restored' in x for x in g.debug))),flush=True)
        assert g.run(g.entry,(BASE,0,0))==1
        assert g.authenticated and g.replied and g.retired and g.video_acks==12
        assert not g.allocations and not g.reserved and not g.loaded
        assert [e[:3] for e in g.touch_reports]==list(g.gesture)
        assert g.accepted[0]==b'\xf8\x2a\xe8\x03'*960
        if mode=='normal':
            reference=g.checks
            steady=g.heap[-1]
            assert len(reference)==12
        elif mode=='padded':
            assert g.checks==reference
            if '--baseline' not in sys.argv:assert g.local_buffer_requests[-2:]==[65536+80]*2
        else:
            assert g.checks==reference[:2]+reference[6:]
            assert sum('IDR restored' in x for x in g.debug)==1
            if '--baseline' not in sys.argv:assert g.heap[-1]<=steady


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with TemporaryDirectory(prefix='storage49-') as tmp:
        run(Path(tmp),DEPS,True,candidate=trial,dev48='--baseline' in sys.argv,dev49='--baseline' not in sys.argv)
