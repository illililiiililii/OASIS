"""Execute the pinned .061 AVNSysInit startup routine with RAM-only WinCE API doubles."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack_from
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_PROT_EXEC, UC_PROT_READ
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR)
from ce_recovery_entry import hive_value
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from accel_inventory import xip, tables, calls
from gd13my_recovery_preflight import ROM_SHA256
from phase1_rom import inspect_rom, expand

PRIMARY = r'\DISKA3\System\calib.bak'
SECOND = r'\DISKA3\System\calib.cgf'
TOUCH = r'HARDWARE\DEVICEMAP\TOUCH'
INVALID = 0xffffffff
HEAP, STACK, EXIT = 0x20000, 0x30000, 0x40000


def wide(value):
    return (value + '\0').encode('utf-16-le')


def simulate(parts, sites, launches, available, missing, late):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x11000, 0x2000, UC_PROT_READ | UC_PROT_EXEC)
    cpu.mem_map(0x13000, 0x2000)
    for rva, data, _, va in parts:
        assert va == 0x10000 + rva
        cpu.mem_write(va, data)
    cpu.mem_map(HEAP, 0x1000)
    cpu.mem_map(STACK - 0x1000, 0x1000)
    cpu.reg_write(UC_ARM_REG_SP, STACK)
    cpu.reg_write(UC_ARM_REG_LR, EXIT)
    calib = wide('1 1 2 2 3 3 4 4 5 5')
    blob = pack('<I', len(calib)) + calib
    files, sleeps, signals, writes, observed = [], [], [], [], set()
    pos = last = 0
    allocated = False

    def string(pointer):
        data = bytes(cpu.mem_read(pointer, 128))
        return data.decode('utf-16-le', errors='replace').split('\0', 1)[0]

    def write32(ptr, value):
        cpu.mem_write(ptr, pack('<I', value))

    def hook(uc, pc, size, context):
        nonlocal pos, last, allocated
        if pc not in sites:
            assert 0x1157c <= pc <= 0x116e4 or 0x11700 <= pc <= 0x11ab0 or 0x11d64 <= pc <= 0x11d74, hex(pc)
            return
        api = sites[pc]
        observed.add(api)
        a, b, c, d = (uc.reg_read(reg) for reg in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3))
        extra = unpack_from('<5I', uc.mem_read(uc.reg_read(UC_ARM_REG_SP), 20))
        result = 0
        if api == 'CreateFileW':
            path = string(a)
            assert path in (PRIMARY, SECOND) and (b, c, d, *extra[:3]) == (0x80000000, 0, 0, 3, 0, 0)
            files.append(path)
            ok = path in available and sum(sleeps) >= late
            result, last = (44, 0) if ok else (INVALID, missing)
            pos = 0
        elif api == 'CloseHandle':
            assert a in (44, INVALID)
            result = int(a == 44)
        elif api == 'GetLastError':
            result = last
        elif api == 'GetFileSize':
            assert a == 44
            result = len(blob)
        elif api == 'ReadFile':
            assert a == 44 and pos + c <= len(blob)
            uc.mem_write(b, blob[pos:pos+c])
            pos += c
            write32(d, c)
            result = 1
        elif api == 'malloc':
            assert not allocated and a == len(calib)
            allocated = True
            result = HEAP
        elif api == 'free':
            assert allocated and a == HEAP
            allocated = False
        elif api == 'Sleep':
            sleeps.append(a)
        elif api == 'GetTickCount':
            result = sum(sleeps)
        elif api == 'RegOpenKeyExW':
            assert a == 0x80000002 and string(b) == TOUCH
            write32(extra[0], 45)
        elif api == 'RegSetValueExW':
            assert a == 45 and c == 0
            key = string(b)
            data = bytes(uc.mem_read(extra[0], extra[1]))
            assert (key, d, data) in [('CalibrationData', 1, calib), ('CalibCheck', 4, bytes(4))]
            writes.append(key)
        elif api == 'RegCreateKeyExW':
            assert a == 0x80000002 and string(b) == 'init'
            write32(extra[3], 46)
            write32(extra[4], 2)  # HKLM init already present
        elif api == 'RegEnumValueW':
            assert a == 46
            if b >= len(launches):
                result = 259
            else:
                key, value = launches[b]
                uc.mem_write(c, wide(key))
                write32(d, len(key))
                write32(extra[1], 1)
                uc.mem_write(extra[2], wide(value))
                write32(extra[3], len(wide(value)))
        elif api == 'RegCloseKey':
            assert a in (45, 46)
        elif api in ('wcsncmp', 'wcscmp'):
            n = c if api == 'wcsncmp' else None
            result = int(string(a)[:n] != string(b)[:n])
        elif api == '_wtol':
            result = int(string(a))
        elif api == 'SignalStarted':
            signals.append(a)
        elif api in ('CeSetThreadPriority', 'NKDbgPrintfW'):
            result = 1
        else:
            raise AssertionError((hex(pc), api))
        uc.reg_write(UC_ARM_REG_R0, result)
        uc.reg_write(UC_ARM_REG_LR, pc + 4)
        uc.reg_write(UC_ARM_REG_PC, pc + 4)

    cpu.hook_add(UC_HOOK_CODE, hook)
    cpu.emu_start(0x11700, EXIT, count=10000)
    assert cpu.reg_read(UC_ARM_REG_PC) == EXIT and cpu.reg_read(UC_ARM_REG_SP) == STACK and not allocated
    return dict(opens=files, requested_sleep_ms=sleeps, signals=signals, touch_writes=writes,
                calls=sorted(observed))


def audit(path):
    image = path.read_bytes()
    if sha256(image).hexdigest() != ROM_SHA256:
        raise ValueError('Wrong ROM')
    toc, read = inspect_rom(image, include_reader=True)
    modules = {r['name'].lower(): r for r in toc['contents'] if r['kind'] == 'module'}
    hive, = [r for r in toc['contents'] if r['name'] == 'default.hv']
    data = read(hive['stored_va'], hive['packed'])[0]
    if hive['packed'] != hive['unpacked']:
        data = expand(data, hive['unpacked'])
    entries = [(name, hive_value(data, offset, name)) for name, offset in
               [('Launch100', 0x30eaa), ('Launch25', 0x30e36)]]
    assert entries == [('Launch100', 'AutoStartUp.exe'), ('Launch25', 'AVNSysInit.exe')]
    core = tables(*xip(modules['coredll.dll'], read)[1:])[0]
    base, parts, dirs = xip(modules['avnsysinit.exe'], read)
    imports = tables(parts, dirs)[1]
    edges, thunks = calls(parts, base, imports)
    assert any(base+a == 0x11c30 and base+b == 0x11700 for a, b in edges)
    names = {rva: core[ordinal][1] for rva, (dll, ordinal) in imports.items() if dll.lower() == 'coredll.dll'}
    sites = {base + src: names[thunks[dest]] for src, dest in edges if dest in thunks and thunks[dest] in names}
    results = {}
    for name, paths, missing, delay, order, waits in [
        ('both', [PRIMARY, SECOND], 2, 0, [PRIMARY], []),
        ('second', [SECOND], 2, 0, [PRIMARY, SECOND], []),
        ('no_files', [], 2, 0, [PRIMARY, SECOND], []),
        ('late_mount', [SECOND], 3, 150, [PRIMARY] + [SECOND]*4, [50]*3),
        ('no_volume', [], 3, 0, [PRIMARY] + [SECOND]*21, [50]*20),
        ('no_launch25_record', [], 2, 0, [PRIMARY, SECOND], []),
    ]:
        record = name != 'no_launch25_record'
        row = simulate(parts, sites, entries if record else entries[:1], paths, missing, delay)
        assert row['signals'] == ([25] if record else []), row
        assert row['touch_writes'] == (['CalibrationData', 'CalibCheck'] if paths else []), row
        assert row['opens'] == order and row['requested_sleep_ms'] == waits, row
        results[name] = row
    return dict(rom_sha256=ROM_SHA256, sites={hex(k): v for k, v in sites.items() if k < 0x11ab4}, cases=results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    if not __debug__:
        parser.error('Assertions required')
    print(json.dumps(audit(parser.parse_args().rom), indent=2))
