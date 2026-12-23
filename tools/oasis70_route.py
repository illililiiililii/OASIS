"""Offline shortcut trace. Observe the stock destination before a hash-gated control tap."""

from hashlib import sha256
import re
import sys

import oasis47_phone as phone
import oasis54_home as home
from oasis68_quick import Quick


MENU = "2adf90c93b52e584d7711d4cddc0b7f9d1a106634d1d1359ea64b6ff99edfa74"
MAP = "91d5ae52a35e6c5fcaf5f0cd36d7b4d1f4dffb8a11453f1045ff48b888251199"


def paired(frames):
    # Exact reference for the fixed .061 scene. Never infer success from a closed menu.
    return all(
        [key for step, key in frames if step == n and key in (MENU, MAP)][-2:]
        == [MENU, MAP]
        for n in (1, 2)
    )


class Route(Quick):
    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self.plan = [
            (19300000 + s * 32768, op)
            for s, op in ((22, "tap 778 461"), (57, "tap 53 32"), (94, "end"))
        ]
        self.frames70 = []
        self.samples68 = [19300000 + s * 32768 for s in (20, 26, 36, 52)]

    def save(self, name):
        super().save(name)
        # An OEM flyout may auto-hide between two scheduled screenshots.
        if name != "lcd" or self.clock_ticks() < 20000000:
            return
        path = self.output.parent / "lcd.png"
        if path.exists():
            data = path.read_bytes()
            key = sha256(data).hexdigest()
            if getattr(self, "last70", None) != key:
                self.last70 = key
                self.frames70.append((self.sequence65, key))
                tick = self.clock_ticks()
                print("frame70", tick, key[:12], flush=True)
                dest = path.with_name(f"frame-{key[:12]}.png")
                if (
                    not dest.exists()
                    and len(list(path.parent.glob("frame-*.png"))) < 40
                ):
                    dest.write_bytes(data)

    def issue65(self):
        if self.plan[0][1] == "tap 53 32":
            self.save("control")
            screen = (self.output.parent / "control.png").read_bytes()
            if sha256(screen).hexdigest() != MAP:
                self.plan = [(self.clock_ticks(), "end")]
        super().issue65()

    def run_window(self, *args, **kw):
        try:
            result = super().run_window(*args, **kw)
            if not paired(self.frames70):
                raise ValueError(
                    "both shortcut and control menu/return must be visible"
                )
            return result
        finally:
            print("route70", re.findall(rb"O70 [a-z]+", self.uart.output), flush=True)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise ValueError("new offline tag required")
    tag = sys.argv[1]
    home.Home = Route
    sys.argv[1:] = ["--preview66", tag]
    phone.main(audio50="claim56", offline55=tag, map65=7)
