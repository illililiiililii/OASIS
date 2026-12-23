"""Offline .061 post-dispatch guards with the original scalar FPCRT helpers."""

from hashlib import sha256
from struct import unpack_from

from oasis32_view import ROM
from oasis_timer_block_evidence import ROM_SHA256
from phase1_rom import expand, inspect_rom, module_headers


def module(name):
    raw = ROM.read_bytes()
    assert sha256(raw).hexdigest() == ROM_SHA256
    rom, read = inspect_rom(raw, include_reader=True)
    e, _, secs = module_headers(
        next(r for r in rom["contents"] if r["name"].lower() == name), read
    )
    mem = bytearray(unpack_from("<I", e, 0x14)[0])
    for span, rva, size, va, _, flags, _ in secs:
        if size:
            data, _ = read(va, size if flags & 0x2000 else min(size, span))
            if flags & 0x2000:
                data = expand(data, int.from_bytes(data[:3], "little"))
            mem[rva : rva + len(data)] = data
    return mem, unpack_from("<I", e, 0x24)[0]


def ordinal(mem, off, n):
    base, count, _, arr = unpack_from("<IIII", mem, off + 16)
    assert base <= n < base + count
    return unpack_from("<I", mem, arr + 4 * (n - base))[0]


def check():
    import json
    import struct

    import pefile
    from oasis65_stock import PINS, stock
    from unicorn import UC_ARCH_ARM, UC_MODE_ARM, Uc
    from unicorn.arm_const import (
        UC_ARM_REG_C1_C0_2,
        UC_ARM_REG_FPEXC,
        UC_ARM_REG_PC,
        UC_ARM_REG_R0,
        UC_ARM_REG_R5,
    )

    files = {k.lower(): v for k, v in stock().items()}
    pins = json.loads(PINS.read_text(encoding="utf8"))
    for name in ("drfish.exe", "gddmedia.exe"):
        assert sha256(files[name]).hexdigest() == pins[name]["sha256"]
    pe = pefile.PE(data=files["drfish.exe"])
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x10000, 0x300000)
    cpu.mem_write(0x1DB50, pe.get_data(0xDB50, 0xC0))
    core, cd = module("coredll.dll")
    fp, fd = module("fpcrt.dll")
    cpu.mem_write(0x100000, bytes(fp))
    # Isolated ARM interpreter for the stock scalar double helpers only.
    cpu.reg_write(UC_ARM_REG_C1_C0_2, 0xF00000)
    cpu.reg_write(UC_ARM_REG_FPEXC, 1 << 30)
    imports = {
        i.address: i.ordinal
        for d in pe.DIRECTORY_ENTRY_IMPORT
        if d.dll.lower() == b"coredll.dll"
        for i in d.imports
    }
    for ptr, n in [(0x1DC0C, 998), (0x1DC08, 969)]:
        addr = unpack_from("<I", cpu.mem_read(ptr, 4))[0]
        start = ordinal(core, cd, imports[addr])
        assert core[start : start + 11] == f"FPCRT.#{n}".encode() + b"\0"
        cpu.mem_write(addr, struct.pack("<I", 0x100000 + ordinal(fp, fd, n)))
    result = []
    for flags, second, x in [
        (3, 2, 0),
        (3, 2, 1),
        (5, 3, 0xFFFFFFFF),
        (1, 2, 1),
        (3, 1, 1),
    ]:
        cpu.reg_write(UC_ARM_REG_R5, 0x30000)
        cpu.mem_write(0x300A0, bytes((flags, second)))
        cpu.mem_write(0x30040, struct.pack("<I", x))
        cpu.mem_write(0xB83F0, b"ABCD")
        from unicorn import UC_HOOK_CODE

        h = cpu.hook_add(
            UC_HOOK_CODE, lambda c, *_: c.emu_stop(), begin=0x1DC00, end=0x1DC00
        )
        cpu.emu_start(0x1DB50, 0x1DBA0, count=60)
        cpu.hook_del(h)
        fall = cpu.reg_read(UC_ARM_REG_PC) == 0x1DBA0
        assert fall == bool(x and second > 1 and flags & 1 and flags & 6)
        if not fall:
            assert cpu.reg_read(UC_ARM_REG_PC) == 0x1DC00 and not any(
                cpu.mem_read(0xB83F0, 4)
            )
        result.append([flags, second, x, fall])
    # The media scene constructor reaches setup only if the wrapper succeeds.
    media = pefile.PE(data=files["gddmedia.exe"])
    cpu.mem_write(0x42BD0, media.get_data(0x32BD0, 8))
    for status in (0, 1):
        cpu.reg_write(UC_ARM_REG_R0, status)
        cpu.emu_start(0x42BD0, 0x42C68, count=2)
        assert cpu.reg_read(UC_ARM_REG_PC) == (0x42BD8 if status else 0x42C64)
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(check())
