"""Inject a single read fault after the in-flight camera trigger on a disposable guest."""
import sys
from av10_io import inject
from av14_touch import Touch, trial
from view_gd13my import DISK_START_LBA


def probe(mode):
    # The 524288-sector partition is pinned by the base-image check.
    base = inject(Touch, DISK_START_LBA + 2048, mode, 16384, sectors=524288)

    class RearFault(base):
        step = 0
        deadline14 = None

        def log13(self, kind, **data):
            if kind == 'on':
                self.step = 1
                self.deadline14 = self.clock_ticks() + 12*32768
            elif kind == 'lcd':
                self.step = 0
                if len(self.frames13) >= 2:
                    self.deadline14 = None
            elif kind == 'off':
                self.step = 0
            return super().log13(kind, **data)

        def record(self, kind, **data):
            # av10_io historically selected RB only. This sample covers any DiskA read.
            event = 'read_request' if kind=='rb-read' else kind
            self.log13('mmc_'+event, **data)

        def poll_devices(self, cpu):
            if self.deadline14 is not None and self.clock_ticks() >= self.deadline14:
                self.log13('mmc_deadline', waiting=bool(self.pending), fired=self.fired)
                self.deadline14 = None
                self.closing.set()
            super().poll_devices(cpu)
    return RearFault


if __name__=='__main__':
    trial.VirtualTiming=probe(sys.argv[1])
    mode = sys.argv[3] if len(sys.argv)==4 else 'control14'
    if mode not in ('control14','lower14') or len(sys.argv) not in (3,4):
        raise ValueError('Invalid profile')
    sys.exit(trial.main(mode,sys.argv[2]))
