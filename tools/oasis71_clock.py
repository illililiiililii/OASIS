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
        if self.uart.output.count(b"O72 ") != getattr(self,"seen72",0):
            events=bytes(self.uart.output).split(b"O72 ")[1:]
            for event in events[getattr(self,"seen72",0):]:
                print("timer72",self.clock_ticks(),event[:62].split(b"\r",1)[0].decode("ascii","replace"),flush=True)
            self.seen72=len(events)
        super().operator_input()


if __name__ == "__main__":
    repair = sys.argv[1:2] == ["--map72"]
    trace = sys.argv[1:2] == ["--trace72"]
    if trace or repair:
        del sys.argv[1]
    if not __debug__ or len(sys.argv) != 2:
        raise ValueError("new offline tag required")
    tag = sys.argv[1]
    home.Home = Time71
    sys.argv[1:] = ["--preview66", tag]
    phone.main(audio50="claim56", offline55=tag, map65=11 if repair else 10 if trace else 9)
