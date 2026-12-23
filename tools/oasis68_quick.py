"""GDdNavi clock comparison and offline My Menu shortcut on map65=5."""

import sys

import oasis47_phone as phone
import oasis54_home as home
from oasis68_clock import Clock


class Quick(Clock):
    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self.plan = self.plan[2:-1] + [
            (19300000 + s * 32768, op) for s, op in ((249, "tap 778 461"), (280, "end"))
        ]


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise ValueError("new offline tag required")
    tag = sys.argv[1]
    home.Home = Quick
    sys.argv[1:] = ["--preview66", tag]
    phone.main(audio50="claim56", offline55=tag, map65=5)
