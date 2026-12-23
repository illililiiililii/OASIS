"""Collect exact intermediate FM bodies from an unmodified .061 COW boot, no phone."""
import sys
from hashlib import sha256

import oasis54_home as home
from oasis58_source import PLAN, READY
from oasis57_guest import stock_fm57
from oasis68_planes import FM_BODY74, TRANSITION72, fm_parts74
from pathlib import Path
from PIL import Image, ImageChops


BACKGROUND = "5a2d5095116dedf0a4049baa4033d631f8e5813a2747f8c0ccb0e32ad813e17c"
TUNED = "f28d3cf3561a7133ebf4a69cecdaee9f6494f19ce687c66c719a875c8f658886"


def validate_pair(blank, tuned):
    """Check both stock layouts without treating a reconstruction as a capture."""
    if (blank.size != (800, 480) or tuned.size != blank.size
            or sha256(blank.tobytes()[180000:]).hexdigest()
            != BACKGROUND
            or sha256(tuned.tobytes()[180000:]).hexdigest()
            != TUNED):
        raise ValueError("unknown stock backgrounds")
    delta = ImageChops.difference(blank, tuned).crop((0, 75, 800, 480)).getbbox()
    if delta != (324, 174, 527, 224):
        raise ValueError("unexpected station bounds")
    path = Path(__file__).resolve().parents[1] / "docs/research/gd13my-hardware-acceleration/oasis57/fm57.png"
    with Image.open(path) as image:
        target = image.convert("RGB")
    if not stock_fm57(target.tobytes()):
        raise ValueError("unexpected base FM")
    region = (300, 123, 503, 173)
    target.paste(blank.crop(region), region)
    if (sha256(target.tobytes()).hexdigest() != TRANSITION72
            or fm_parts74(target.tobytes())[1] != FM_BODY74):
        raise ValueError("different intermediate LCD")
    print("stock FM station background verified", TRANSITION72)
    return target.tobytes()


class StockFM(home.Home):
    requested = 0
    next_tick = 0
    complete = False

    def operator_input(self):
        if self.navigation_ready and not self.requested:
            # navigation_ready can precede the first map. Reuse the stock
            # source trial's first button edge and its next action boundary.
            now = self.clock_ticks()
            if not hasattr(self, "ready73"):
                self.ready73 = now
            if now - self.ready73 < PLAN[0][0] - READY:
                return
            self.requested = now
            self.bodies = set()
            for down in (True, False):
                self.micom.panel_source("radio", down)
            print("radio73", self.requested, flush=True)
        self.observe73()

    def publish_frame(self):
        super().publish_frame()
        self.observe73()

    def observe73(self):
        if not self.requested or self.closing.is_set():
            return
        now = self.clock_ticks()
        if now < self.next_tick:
            return
        self.next_tick = now + 256
        if now - self.requested > PLAN[1][0] - PLAN[0][0]:
            self.closing.set()
            return
        info, pixels = self.display.capture_rgb(self.cpu.mem_read, self.contains_ram)
        if (not pixels or len(pixels) < 1152000 or info.get("uyvy_planes")
                or (info["width"], info["height"]) != (800, 480)):
            return
        digest = sha256(memoryview(pixels)[-972000:]).hexdigest()
        if digest not in self.bodies and len(self.bodies) < 32:
            self.bodies.add(digest)
            self.save(f"body{len(self.bodies)}")
            print("stock73", now, len(self.bodies), digest, flush=True)
        if digest == BACKGROUND:
            self.blank = Image.frombytes("RGB", (800, 480), bytes(pixels[-1152000:]))
        if digest == TUNED and hasattr(self, "blank"):
            validate_pair(self.blank, Image.frombytes("RGB", (800, 480), bytes(pixels[-1152000:])))
            self.save("final")
            StockFM.complete = True
            self.closing.set()


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise ValueError("fresh offline trial name required")
    home.Home = StockFM
    home.main(sys.argv[1], False, stock59=True, stock65=True)
    if not StockFM.complete:
        raise RuntimeError("no verified stock FM body")
