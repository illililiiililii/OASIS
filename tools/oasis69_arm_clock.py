"""Execute stock .061 timer guards and cache stores, stopping before GDI."""

from hashlib import sha256
from pathlib import Path
from struct import pack

import pefile
from unicorn import UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_ARM, Uc
from unicorn.arm_const import (
    UC_ARM_REG_LR,
    UC_ARM_REG_PC,
    UC_ARM_REG_R0,
    UC_ARM_REG_R1,
    UC_ARM_REG_SP,
)


def verify(path):
    data = Path(path).read_bytes()
    if (
        sha256(data).hexdigest()
        != "f036fd42b1b9500ddd20f6d087da6ac5cea6ea91cfd11ec622b66ca296fa64c3"
    ):
        raise ValueError("wrong .061 map")
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x10000, 0x1100000)
    cpu.mem_write(0x10000, pefile.PE(data=data).get_memory_mapped_image())
    timer, app, flags, ctrl, cache, sp = (
        0xE00000,
        0xE10000,
        0xE20000,
        0xE30000,
        0xE40000,
        0xF00000,
    )

    def put(p, n):
        cpu.mem_write(p, pack("<I", n))

    def at(p):
        return int.from_bytes(cpu.mem_read(p, 4), "little")

    put(0x4DD88C, app)
    put(0x4DD890, flags)
    put(timer + 0x9B4, ctrl)
    put(app + 0x1C, cache)

    def hook(c, pc, size, _):
        if pc == 0x117B14:
            out = c.reg_read(UC_ARM_REG_R1)
            put(out + 4, 9)
            put(out + 12, 13)
            c.reg_write(UC_ARM_REG_PC, c.reg_read(UC_ARM_REG_LR))
        elif pc in (0x8C08C, 0x19300, 0x193FC):
            c.emu_stop()

    for pc in (0x117B14, 0x8C08C, 0x19300, 0x193FC):
        cpu.hook_add(UC_HOOK_CODE, hook, begin=pc, end=pc)

    def check(expect, slot=12, enabled=1, busy=0, minute=8, mode=0, diff=0):
        put(timer + 0x70, slot)
        put(flags + 0x686, enabled)
        put(ctrl + 0x314, busy)
        put(app + 0x174, mode)
        put(cache + 0x36CD0, 9)
        put(cache + 0x36CCC, minute)
        put(cache + 0x37480, diff)
        put(cache + 0x37484, 0)
        cpu.reg_write(UC_ARM_REG_SP, sp)
        cpu.reg_write(UC_ARM_REG_R0, timer)
        cpu.reg_write(UC_ARM_REG_R1, 0)
        cpu.emu_start(0x8BFE4, 0, count=300)
        result = cpu.reg_read(UC_ARM_REG_PC), at(cache + 0x36CCC), at(cache + 0x37484)
        if result != (
            expect,
            13 if expect == 0x19300 else minute,
            diff if expect == 0x19300 else 0,
        ):
            raise ValueError(result)

    check(0x8C08C, slot=0xFFFFFFFF)
    check(0x8C08C, enabled=0)
    check(0x8C08C, busy=1)
    for mode in (0, 1):
        check(0x19300, mode=mode)
        check(0x193FC, minute=13, mode=mode)
        check(0x193FC if mode else 0x19300, minute=13, mode=mode, diff=1)
    print("9 ARM clock branches verified")


if __name__ == "__main__":
    import sys

    verify(sys.argv[1])
