"""Manual projection teardown with idle IN held. No physical devices."""
from unittest.mock import patch
import sys

from check100_trace import ROOT,TRACE,renderer,main
from check104_external import TAG,ExternalHome


class Drain109(ExternalHome):
    goodbye_tick=None
    cleanup_timeout=False

    def publish_frame(self):
        super().publish_frame()
        if self.phone_port.goodbye_seen and not self.exit_seen:
            now=self.clock_ticks()
            if self.goodbye_tick is None:
                self.goodbye_tick=now
            elif now-self.goodbye_tick>=2_001_307:
                # Wait107 still lacked both mandatory lifecycle events here.
                # Keep exit_seen false, save the failed run and fail the launch.
                self.cleanup_timeout=True
                self.closing.set()


def run(n,*,baseline=False):
    tag=TAG+('Wait' if baseline else 'WaitPresent')+n
    if not __debug__ or not n.isascii() or not n.isdecimal() or (ROOT/tag).exists():
        raise ValueError('fresh numbered PC-only run required')
    with patch.dict(renderer.PROFILES,{56:TRACE}):
        main(tag,'retire','stages',guest=Drain109,home=True,renderer=56)


if __name__=='__main__':
    from check109_present import run as launch
    baseline=sys.argv[1:2]==['baseline']
    n,=sys.argv[2:] if baseline else sys.argv[1:]
    launch(n,baseline=baseline)
