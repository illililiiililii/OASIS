"""PC control for chain39: move the same 12 guidance packets 8 or 12 media credits later."""
import sys

import oasis39_chain_guest as chain

bench = chain.guest


class LateGuide(bench.Dual):
    begin = 12

    def start_playback(self, session):
        if session == 36:
            assert self.blocks == 1 and self.pcm_burst == 24 and not self.guide_first
            return bench.v.GearheadStartupPhone.start_playback(self, session)
        return super().start_playback(session)

    def pump_playback(self):
        if self.pcm_session == 36:
            if self.pcm_remaining > self.begin:
                return bench.v.GearheadStartupPhone.pump_playback(self)
            if self.pcm_remaining == self.begin and not getattr(self, "started_late", False):
                if self.pcm_due is None or self.quiescing or bench.v.monotonic() < self.pcm_due:
                    return
                assert not self.guide_acks and not self.guide_busy
                self.started_late = True
                self.send(0x8001, bytes([8, self.guide_session, 16, 0]), channel=6)
                print('late guide', self.clock(), self.pcm_remaining, flush=True)
        return super().pump_playback()


if __name__ == "__main__":
    if sys.argv[3:] not in ([], ['--offset8']):
        raise ValueError('expected DLL virtual-chain39-<new> [--offset8]')
    if '--offset8' in sys.argv[3:]:
        LateGuide.begin = 16
    bench.Dual = LateGuide
    chain.main(sys.argv[1], sys.argv[2], 'pcm48')
