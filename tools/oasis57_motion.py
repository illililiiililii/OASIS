"""Explicit local PC Samsung trial. Numeric counters only, no media exports."""
import sys
from time import monotonic
from tempfile import TemporaryDirectory
from pathlib import Path

from oasis49_live import Controls, phone


class Motion(Controls):
    last_sample = 0
    last_rgb = None

    def poll(self, m):
        now = monotonic()
        if m.first and now-self.last_sample >= 1:
            self.last_sample = now
            _, picture = m.display.capture_rgb(m.cpu.mem_read,m.contains_ram)
            # A non-personal measure of LCD activity, excluding launcher and clock.
            if picture and len(picture) >= 1152000:
                pixels = bytes(picture[-1152000:])[:400*2400:48]
                changed = -1 if self.last_rgb is None else sum(a!=b for a,b in zip(pixels,self.last_rgb))
                self.last_rgb = pixels
                s = m.monitor.stats
                print("motion",round(1000*(now-m.start_wall)),m.clock_ticks(),
                      *(s[k] for k in ("video_data","video_ack_sent","music_data","lc_frames",
                        "touch_up","video_stop","lc_rejoin","wave_nonzero")),
                      changed, phone.v.sample_free_pages(m).get("guest_available_bytes"),flush=True)
        return super().poll(m)


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in (["--samsung","retire56"],["--samsung","focus57"]):
        raise SystemExit("explicit --samsung retire56 or --samsung focus57 required")
    with TemporaryDirectory(prefix="motion-",dir=phone.lab.WORK/"astra57") as d:
        print("control directory",Path(d).name,flush=True)
        phone.main(Motion(Path(d)/"controls"),audio50=sys.argv[2])
