"""Offline home-to-map clock handoff. No time, RTC or input injection during observation."""

import sys

import oasis47_phone as phone
import oasis54_home as home
from oasis65_replay import observed


class Clock(observed(home.Home, False, "chime66")):
    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        start = 19300000
        self.plan = [
            (start + seconds * 32768, op)
            for seconds, op in (
                (0, "nav"),
                (18, "tap 140 33"),
                (153, "tap 189 431"),
                (228, "tap 140 33"),
                (246, "end"),
            )
        ]
        self.samples68 = [
            start + s * 32768 for s in (25, 90, 154, 158, 166, 190, 220, 240)
        ]

    def operator_input(self):
        tick = self.clock_ticks()
        if self.samples68 and tick >= self.samples68[0]:
            target = self.samples68.pop(0)
            self.save("clock%d" % ((target - 19300000) // 32768))
            print("clock68", target, tick, flush=True)
        super().operator_input()


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise ValueError("new offline tag required")
    tag = sys.argv[1]
    home.Home = Clock
    sys.argv[1:] = ["--preview66", tag]
    phone.main(audio50="claim56", offline55=tag, map65=4)
