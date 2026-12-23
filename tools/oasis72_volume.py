"""Exercise the home shortcut and original navigation volume in a disposable .061 guest."""

import sys
from hashlib import sha256
from pathlib import Path

from PIL import Image

import oasis47_phone as phone
import oasis54_home as home
from oasis65_replay import schedule
from oasis68_clock import Clock


def watch_volume(guest):
    """Read-only .061 dispatch trace. No general event log or real phone input."""
    from observe_navi56 import Navigator
    from gd13my_arm import instruction
    from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R3

    from unicorn import UC_HOOK_CODE
    from unicorn.arm_const import UC_ARM_REG_R5, UC_ARM_REG_R9, UC_ARM_REG_R10

    class PointerTrace(Navigator):
        def __init__(self, g):
            super().__init__(g)
            self.poll74 = -1
            self.targets = {}
            for addr in (0xab8d8, 0xab8dc):
                g.cpu.hook_add(UC_HOOK_CODE, self.dispatch, begin=addr, end=addr)

        def entry(self, cpu, pc, size, data):
            super().entry(cpu, pc, size, data)
            if (pc == 0x2cf1f4 and guest.sequence65 >= 13 and size == 4
                    and instruction(cpu, pc+12) == 0x3273b4
                    and instruction(cpu, 0x283f74) == 0x327050):
                self.poll74 = guest.clock_ticks()

        def dispatch(self, cpu, pc, size, _):
            # Korean .061 stock resume and the existing menu branch. Only
            # observe offline test gestures, not general message contents.
            if (guest.sequence65 < 13 or size != 4
                    or instruction(cpu, 0x283f74) != 0x327050
                    or instruction(cpu, 0xab8d8) >> 24 != 0xea):
                return
            msg = cpu.reg_read(UC_ARM_REG_R9)
            kind = instruction(cpu, msg + 4)
            if kind not in (0x201, 0x202, 0x203, 0x1f, 0x215):
                return
            target = instruction(cpu, msg)
            point = instruction(cpu, msg + 12) if kind >= 0x201 and kind <= 0x203 else 0
            print("dispatch74", guest.clock_ticks(), hex(pc), hex(cpu.reg_read(UC_ARM_REG_R5)),
                  hex(cpu.reg_read(UC_ARM_REG_R10)),
                  self.targets.setdefault(target, len(self.targets)+1), hex(kind),
                  point & 65535, point >> 16, flush=True)

        def note(self, **row):
            pass

        def receive(self, cpu, pc, size, _):
            if guest.sequence65 < 13 or size != 4:
                return
            msg = cpu.reg_read(UC_ARM_REG_R1)
            if msg not in (0x201, 0x202, 0x203):
                return
            point = cpu.reg_read(UC_ARM_REG_R3)
            hwnd = cpu.reg_read(UC_ARM_REG_R0)
            print("pointer73", guest.clock_ticks(), hex(pc), self.identity(cpu),
                  self.targets.setdefault(hwnd, len(self.targets)+1), hex(msg), point & 65535, point >> 16,
                  instruction(cpu, 0x283f74) == 0x327050, flush=True)

    return PointerTrace(guest)


class Volume72(Clock):
    restored = False

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Existing .061 menu route and settings values. No injected settings.
        plan = schedule(False, "idle65")
        self.plan = plan[:9] + plan[13:15]
        start = plan[14][0] + 40 * 32768
        self.plan.append((start - 20 * 32768, "tap 140 33"))
        self.plan.append((start, "tap 778 461"))
        self.samples68 = []
        self.plan.append((start + 65 * 32768, "end"))
        root = Path(__file__).resolve().parents[1] / "docs/research/gd13my-hardware-acceleration/oasis72"
        self.steps72 = []
        for level, action in ((10, "tap 117 95"), (11, "tap 117 307"), (10, None)):
            with Image.open(root / f"volume{level}.png") as image:
                refs = [self.panel(image)]
                if level == 11:
                    # Both pressed and released plus states carry the same scale.
                    with Image.open(root / "volume10.png") as released:
                        image.paste(released.crop((81, 66, 155, 390)), (81, 66))
                    refs.append(self.panel(image))
                self.steps72.append((refs, action))
        self.next72 = start
        self.seen73 = None
        self.frames73 = set()
        self.observer73 = watch_volume(self)

    def submit_input(self, sample, ticks):
        before = self.held_contact
        super().submit_input(sample, ticks)
        if (before is None) != (self.held_contact is None) and self.sequence65 >= 13:
            print("contact73", ticks, sample, flush=True)

    @staticmethod
    def panel(image):
        return image.crop((7, 66, 155, 390)).convert("RGB").tobytes()

    def publish_frame(self):
        super().publish_frame()
        if getattr(self, "steps72", None):
            self.observe_panel72()

    def observe_panel72(self):
        tick = self.clock_ticks()
        if self.steps72 and tick >= self.next72 and len(self.plan) == 1:
            self.next72 = tick + 256
            _, pixels = self.display.capture_rgb(self.cpu.mem_read, self.contains_ram)
            if pixels and len(pixels) >= 1152000:
                lcd = Image.frombytes("RGB", (800, 480), bytes(pixels[-1152000:]))
                panel = self.panel(lcd)
                digest = sha256(panel).digest()
                if digest not in self.frames73 and len(self.frames73) < 24:
                    self.frames73.add(digest)
                    self.save(f"transition{len(self.frames73)}")
                    print("transition73", tick, len(self.frames73), flush=True)
                # A painted panel can still belong to the opening gesture.
                # Require a released pointer and a stable, exact panel on
                # two distinct CE ticks before a new operator gesture.
                if (panel not in self.steps72[0][0] or self.held_contact is not None
                        or not self.pointer.empty() or self.touch.pending is not None):
                    self.seen73 = None
                    return
                if self.seen73 == panel:
                    # First LCD paint can predate the original navigation
                    # application's return to its GetMessage loop.
                    if self.observer73.poll74 <= self.paint74:
                        return
                    print("ready74", self.paint74, self.observer73.poll74, flush=True)
                    self.seen73 = None
                    _, action = self.steps72.pop(0)
                    self.save(f"match{3 - len(self.steps72)}")
                    print("panel72", tick, len(self.steps72), flush=True)
                    if action:
                        self.plan.insert(0, (tick, action))
                    else:
                        Volume72.restored = True
                elif self.seen73 != panel:
                    self.paint74 = tick
                    self.seen73 = panel

    def operator_input(self):
        self.observe_panel72()
        tick = self.clock_ticks()
        if self.plan and self.plan[0][1] == "end" and tick >= self.plan[0][0]:
            print("volume72", "incomplete" if self.steps72 else "restored", flush=True)
        super().operator_input()


if __name__ == "__main__":
    combined = sys.argv[2:] == ["--combined"]
    if not __debug__ or not (len(sys.argv) == 2 or combined):
        raise ValueError("supply a fresh offline trial name")
    tag = sys.argv[1]
    home.Home = Volume72
    sys.argv[1:] = ["--preview66", tag]
    phone.main(audio50="claim56", offline55=tag, map65=12 if combined else 11)
    if not Volume72.restored:
        raise RuntimeError("missing stock panel 10 -> 11 -> 10")
