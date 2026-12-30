"""Private PC63, independent synthetic peer, no session or media keys."""
from hashlib import sha256
import json
import sys

from check114_external import External,ROOT,renderer,main,verify_route
from check104_external import Waiting
from check108_route import ParkPeer
from check136_profiles import PANEL142


class ParkWaiting(ParkPeer,Waiting):
    """Keep the real pending read when the virtual phone has nothing to send."""


class Panel(External):
    goodbye_tick=None
    cleanup_timeout=False
    before117=None

    def publish_frame(self):
        super().publish_frame()
        now=self.clock_ticks()
        if self.phase=='projected' and not self.phone_port.discovery:
            if self.before117 is None:
                self.before117=now
            elif now-self.before117>60*renderer.v.GUEST_TICKS_PER_SECOND:
                self.stop_reason='panel142-discovery-timeout'
                self.closing.set()
        if self.phone_port.goodbye_seen and not self.exit_seen:
            if self.goodbye_tick is None:self.goodbye_tick=now
            elif now-self.goodbye_tick>=2_001_307:
                self.cleanup_timeout=True
                self.closing.set()


def run(n):
    if not __debug__ or not n.isascii() or not n.isdecimal() or (ROOT/(PANEL142+n)).exists():
        raise ValueError('use a fresh numbered PC run')
    target,digest,_=renderer.FRESH
    assert sha256(target.read_bytes()).hexdigest()==digest
    main(PANEL142+n,'retire','stages',guest=Panel,home=True,renderer=63)


def inspect(n):
    from check114_audit import compare
    from check123_blocks import ordered
    from check126_latency import split
    view=compare(n,panel=True)
    folder=ROOT/(PANEL142+n)
    data=json.loads((folder/'closed89.json').read_bytes())
    timing=ordered(folder,data,view['audio'],True,(folder/'test.serial.log').read_bytes())
    assert timing['submitted']==12 and timing['refused']==timing['pending']==0
    assert not data['capture']['reset_discard_bytes']
    rows=split(folder.name,timing)
    markers=view['audio']
    assert markers['guide']==12 and markers['video']==42 and markers['video_during_prompt_and_tail']>0
    assert markers['peer']['automatic_resume_tested'] is False
    return dict(**view,layout=data['renderer']['lease141'],blocks=rows,
                submitted=timing['submitted'],refused=timing['refused'],
                reset_discard_bytes=data['capture']['reset_discard_bytes'],goodbye_ms=timing['goodbyems'])


def audit(n):
    view=inspect(n)
    for src in ('waveout','dma','post_dma'):
        signal=view['audio'][src]
        assert signal['internal_zero_frames']==0 and abs(signal['span_ms']-240)<=1000/signal['rate'],src
    return view


if __name__=='__main__':
    action,n=sys.argv[1:]
    if action=='run':
        from check142_panel import run as launch
        launch(n)
    elif action=='audit':
        print(json.dumps(audit(n),indent=2))
    else:raise ValueError('choose run or audit')
