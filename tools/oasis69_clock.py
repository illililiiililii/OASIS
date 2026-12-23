"""Observe .061 map clock after boot. No injection into the timer or map state."""

import sys
from collections import Counter

import oasis47_phone as phone
import oasis54_home as home
from gd13my_arm import instruction
from oasis68_quick import Quick
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import UC_ARM_REG_SP

SITES = {
    0x18EE4: 0xE92D4030,  # positive control: stock_home_refresh_map
    0x117B14: 0xE92D4070,
    0x8BFE4: 0xE92D4070,
    0x8C044: 0xE59549B4,
    0x8C088: 0xEBFE345E,
    0x19254: 0xE59D5008,
    0x192D4: 0xE596301C,
    0x193FC: 0xE59D086C,
}


class Observer(Quick):
    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self.plan = [
            (19300000 + s * 32768, op)
            for s, op in (
                (32, "tap 189 431"),
                (113, "tap 140 33"),
                (138, "tap 778 461"),
                (168, "end"),
            )
        ]
        self.samples68 = [19300000 + s * 32768 for s in (25, 45, 100, 125, 155)]

    def operator_input(self):
        if self.navigation_ready and not hasattr(self, "mark69"):
            self.mark69 = Counter()
            for pc, word in SITES.items():
                self.cpu.hook_add(UC_HOOK_CODE, self.site69, word, begin=pc, end=pc)
            # Hooks are installed late. Retire existing translations containing those sites.
            for pc in SITES:
                self.cpu.ctl_remove_cache(pc - 128, pc + 4)
        super().operator_input()

    def site69(self, cpu, pc, size, word):
        try:
            if size != 4 or instruction(cpu, pc) != word:
                return
            self.mark69[hex(pc)] += 1
            if pc in (0x18EE4, 0x19254, 0x8BFE4, 0x117B14):
                ctl = instruction(cpu, 0x4DD88C)
                if ctl and ctl == instruction(cpu, 0x7BAA64):
                    cache = instruction(cpu, ctl + 0x1C)
                    if cache:
                        pair = (
                            instruction(cpu, cache + 0x36CD0),
                            instruction(cpu, cache + 0x36CCC),
                        )
                        if pair != getattr(self, "cache69", None):
                            print(
                                "cache69", self.clock_ticks(), hex(pc), pair, flush=True
                            )
                            self.cache69 = pair
            if pc == 0x19254:
                sp = cpu.reg_read(UC_ARM_REG_SP)
                now = instruction(cpu, sp + 8), instruction(cpu, sp + 16)
                if now != getattr(self, "prev69", None):
                    print("time69", self.clock_ticks(), now, flush=True)
                    self.prev69 = now
        except (UcError, ValueError):
            self.mark69["unreadable"] += 1

    def save(self, name):
        if name != "lcd":
            print("sites69", name, getattr(self, "mark69", None), flush=True)
        super().save(name)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise ValueError("new offline tag")
    tag = sys.argv[1]
    home.Home = Observer
    sys.argv[1:] = ["--preview66", tag]
    phone.main(audio50="claim56", offline55=tag, map65=5)
