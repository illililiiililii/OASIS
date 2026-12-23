"""Count stock timer, clock redraw and positive control on the PC image."""

import sys

import oasis47_phone as phone
import oasis54_home as home
from oasis68_clock import Clock


class Time71(Clock):
    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self.plan = [
            (19300000 + i * 32768, cmd)
            for i, cmd in ((20, "tap 189 431"), (113, "end"))
        ]
        self.samples68 = [19300000 + i * 32768 for i in (15, 46, 109)]

    def operator_input(self):
        counts = tuple(
            self.uart.output.count(b"O71 " + key)
            for key in (b"timer", b"update", b"refresh")
        )
        if counts != getattr(self, "last71", None):
            print("clock71", self.clock_ticks(), counts, flush=True)
            self.last71 = counts
        super().operator_input()


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise ValueError("new offline tag required")
    tag = sys.argv[1]
    home.Home = Time71
    sys.argv[1:] = ["--preview66", tag]
    phone.main(audio50="claim56", offline55=tag, map65=9)
