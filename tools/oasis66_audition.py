"""Isolated .061 WaveOut comparison. No USB medium, phone, AA or power events."""

import sys

from oasis65_replay import observed


def trial(base, clock):
    if clock not in (4500000, 64000000):
        raise ValueError("standard boot or AA audio profile required")

    class Audition(observed(base, False, "chime66")):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            # Same panel through theme and welcome toggle. Audition both at
            # the same volume, independently of the persisted auto-play bits.
            self.plan = self.plan[:19]
            when = self.plan[-1][0]
            self.plan.extend([(when + 160000, "tap 690 277"), (when + 320000, "end")])

        def issue65(self):
            if self.plan[0][1] == "tap 690 223" and not getattr(
                self, "audio_rate66", None
            ):
                self.audio_rate66 = clock
                print("profile66", clock, self.clock_ticks(), flush=True)
                if clock != 4500000:
                    # Existing AA clock transition preserves monotonic time.
                    self.usb_clock_units = clock
                    self.use_usb_clock()
            super().issue65()

        def run_window(self, seconds):
            result = super().run_window(seconds)
            if self.marks66 != (2, 0, 0, 2, 2, 0, 0) or not self.audio_bytes66:
                raise RuntimeError("unconfirmed .061 preview")
            return result

    return Audition


def main():
    if not __debug__ or len(sys.argv) != 3:
        raise ValueError("expected boot or aa and a new local tag")
    import oasis47_phone as phone
    import oasis54_home as home

    clock = {"boot": 4500000, "aa": 64000000}[sys.argv[1]]
    tag = sys.argv[2]
    home.Home = trial(home.Home, clock)
    sys.argv[1:] = ["--preview66", tag]
    phone.main(audio50="claim56", offline55=tag, map65=3)


if __name__ == "__main__":
    main()
