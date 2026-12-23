"""Offline CE only. Replay the native seven taps and both theme previews."""

import sys

import oasis47_phone as phone
import oasis54_home as home
from oasis66_audition import trial


class Preview(trial(home.Home, 64000000)):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.plan = self.plan[:19]
        assert self.plan[-1][1] == "tap 690 223"
        start = self.plan[-1][0]
        self.plan.extend(
            (start + int(t * 32768), op)
            for t, op in (
                (10, "tap 690 277"),
                (20, "tap 481 273"),
                (26, "tap 500 332"),
                (32, "tap 492 384"),
                (39, "tap 493 166"),
                (46, "tap 704 32"),
                *((53 + i * 0.875, "tap 615 244") for i in range(7)),
                (66, "end"),
            )
        )


if __name__ == "__main__":
    approved = sys.argv[1:2] == ["--approved71"]
    if approved:
        del sys.argv[1]
    if not __debug__ or len(sys.argv) != 2:
        raise ValueError("new tag")
    tag = sys.argv[1]
    home.Home = Preview
    sys.argv[1:] = ["--preview66", tag]
    phone.main(audio50="claim56", offline55=tag, map65=8 if approved else 6)
