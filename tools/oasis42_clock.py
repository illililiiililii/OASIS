"""Read-only .061 clock inventory. Imports and ARM references are not runtime sync proof."""
from pathlib import Path
import re
import struct
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP,
                               UC_ARM_REG_R0, UC_ARM_REG_R1)
from accel_inventory import calls, tables, file_pe, xip, expand, inspect_rom, app_files
from oasis32_view import ROM, lab
from oasis40_package import load


def images(rom, read):
    for row in rom['contents']:
        if row['kind'] == 'module':
            yield row['name'], xip(row, read)
        elif row['name'].lower().endswith(('.exe', '.dll')):
            data = read(row['stored_va'], row['packed'])[0]
            if row['packed'] != row['unpacked']:
                data = expand(data, row['unpacked'])
            yield row['name'], file_pe(data)
    for name, data in app_files(*load(lab.OEM / 'GD13MY')):
        if data[:2] == b'MZ':
            yield Path(name).name, file_pe(data)


def clock_probe(name, base, parts):
    """Exercise .061 ARM in isolated memory. Never set a host or device clock."""
    manual = name.lower() == 'libclock.dll'
    assert base == (0x100000 if manual else 0x10000)
    for year in (2000, 2026):
        stamp = struct.pack('<8H', year, 6, 1, 5, 8, 42, 37, 120)
        cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        cpu.mem_map(base, 0x100000)
        for rva, data, _, _ in parts:
            cpu.mem_write(base+rva, data)
        cpu.reg_write(UC_ARM_REG_SP, base+0xff000)
        cpu.reg_write(UC_ARM_REG_LR, base+0xff800)
        cpu.reg_write(UC_ARM_REG_R0, 60)
        seen = []

        def api(uc, pc, size, _):
            off = pc-base
            addr = uc.reg_read(UC_ARM_REG_R0)
            if manual:
                if off == 0x261c:  # GetSystemTime
                    uc.mem_write(addr, stamp)
                if off == 0x260c:  # SetSystemTime
                    seen.append(bytes(uc.mem_read(addr, 16)))
            elif off == 0x8310:
                assert uc.reg_read(UC_ARM_REG_R1) == 0x411
                buf, n = struct.unpack('<II', uc.mem_read(uc.reg_read(UC_ARM_REG_SP), 8))
                assert n == 16
                uc.mem_write(buf, stamp)
            elif off == 0x82f0:  # SetLocalTime
                seen.append(bytes(uc.mem_read(addr, 16)))
            uc.reg_write(UC_ARM_REG_R0, 1)
            uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

        # Stub settings persistence, time zone API and compiler cookie check
        # in the isolated manual setter. Only the final clock argument is measured.
        stubs = (0x12b4, 0x25ec, 0x25dc, 0x286c, 0x261c, 0x260c) if manual else (0x8310, 0x82f0, 0x1aa8)
        for offset in stubs:
            cpu.hook_add(UC_HOOK_CODE, api, begin=base+offset, end=base+offset)
        cpu.emu_start(base+(0x2378 if manual else 0x7a58), base+0xff800, count=3000)
        assert cpu.reg_read(UC_ARM_REG_PC) == base+0xff800
        assert seen == [stamp[:12]+bytes(2)+stamp[14:] if manual else stamp], seen
        print(name, 'simulated SYSTEMTIME', struct.unpack('<8H', seen[0]))


def main():
    if not __debug__:
        raise ValueError('requires assertions')
    rom, read = inspect_rom(ROM.read_bytes(), include_reader=True)
    core, = [r for r in rom['contents'] if r['name'].lower() == 'coredll.dll']
    symbols, _ = tables(*xip(core, read)[1:])
    count = 0
    for name, (base, parts, dirs) in images(rom, read):
        count += 1
        if name.lower() in ('libclock.dll', 'drfish.exe'):
            clock_probe(name, base, parts)
        exports, imports = tables(parts, dirs)
        targets = {}
        for thunk, (dll, ordinal) in imports.items():
            if dll.lower() not in ('coredll.dll', 'k.coredll.dll'):
                continue
            api = symbols.get(ordinal, [0, ordinal])[1]
            if re.fullmatch(r'Set(LocalTime|SystemTime|TimeZoneInformation)|(?:OEM)?RTC.*', str(api), re.I):
                targets[thunk] = api
        for addr, sym in exports.values():
            if re.search('Set.*(SystemTime|LocalTime|GpsTime)|OEM(Get|Set)RealTime', sym, re.I):
                print(name, hex(addr), sym)
        if targets:
            edges, via = calls(parts, base, targets)
            for thunk, api in targets.items():
                refs = [at for at, v in via.items() if v == thunk]
                print(name, api, hex(thunk), 'refs', *(hex(i) for i in refs),
                      'callers', *(hex(at) for at, dst in edges if dst in refs))
    print('images', count)


if __name__ == '__main__':
    main()
