"""CE offline AV and cue replay, with no physical USB, phone or speaker."""

import sys

import oasis47_phone as phone
import oasis54_home as home
from oasis66_audition import trial


class Preview(trial(home.Home, 64000000)):
    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        start = self.plan[0][0]
        self.plan = [
            (start, "radio"),
            (start + 720000, "dmb"),
            (start + 1440000, "nav"),
        ] + [(t + 2400000, op) for t, op in self.plan]


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise ValueError("new local tag required")
    tag = sys.argv[1]
    home.Home = Preview
    sys.argv[1:] = ["--preview66", tag]
    phone.main(audio50="claim56", offline55=tag, map65=4)
