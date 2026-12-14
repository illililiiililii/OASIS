"""Offline .061 partition-protection and boot retry checks. No device access."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_LR

from ce_recovery_startup9 import (module, boot, PARTS, SETTINGS, RECOVERY, SHELL,
                                  xip, tables, calls, inspect_rom, ROM_SHA256)

STORE, PART, NAME, OUT, REQUEST = 0x20000, 0x21000, 0x22000, 0x23000, 0x24000
STACK, DONE = 0x2f000, 0x30000
READ, WRITE = 0x75c08, 0x79c0c
FIRST, COUNT = 2048, 524288


def driver(path):
    data = path.read_bytes()
    if sha256(data).hexdigest() != ROM_SHA256:
        raise ValueError('Wrong ROM')
    toc, read = inspect_rom(data, include_reader=True)
    modules = {r['name'].lower(): r for r in toc['contents'] if r['kind'] == 'module'}
    core = tables(*xip(modules['coredll.dll'], read)[1:])[0]
    base, parts, dirs = xip(modules['mspart.dll'], read)
    exports, imports = tables(parts, dirs)
    assert base == 0xc0340000
    names = {key: offset for offset, key in exports.values()}
    assert (names['PD_OpenPartition'], names['PD_GetPartitionInfo'],
            names['PD_SetPartitionAttrs'], names['PD_DeviceIoControl']) == (0x1a6c, 0x2804, 0x2504, 0x207c)
    thunks = calls(parts, base, imports)[1]
    for rva, target in [(0x5530, 'wcscpy'), (0x5550, '_wcsicmp'), (0x510c, 'DeviceIoControl'),
                        (0x514c, 'GetLastError')]:
        lib, ordinal = imports[thunks[rva]]
        assert lib.lower() == 'coredll.dll' and core[ordinal][1] == target
    return base, parts, names


class Partition:
    def __init__(self, image, name, initial):
        self.base, parts, self.names = image
        self.vm = vm = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        vm.mem_map(self.base + 0x1000, 0x7000)
        vm.mem_map(0x20000, 0x10000)
        for rva, data, _, addr in parts:
            assert self.base + rva == addr
            vm.mem_write(addr, data)
        label = (name+'\0').encode('utf-16le')
        vm.mem_write(PART, label)
        vm.mem_write(NAME, label)
        vm.mem_write(STORE+0x40, pack('<I', PART))
        vm.mem_write(STORE+0x18, pack('<I', 21))
        vm.mem_write(PART+0x40, pack('<QQ', FIRST, COUNT))
        vm.mem_write(PART+0x60, pack('<I', initial))
        vm.mem_write(PART+0x74, pack('<I', STORE))
        self.forwarded = []
        self.changes = []
        vm.hook_add(UC_HOOK_MEM_WRITE, lambda cpu, _, addr, size, value, data:
                    self.changes.append((addr, size, value)), begin=STORE, end=STACK-0x1000)
        self.accept = True

        def hook(cpu, pc, size, _):
            rva = pc - self.base
            if rva not in thunks:
                return
            a, b, c, d = [cpu.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
            if rva == 0x5530:
                assert (a, b) == (OUT+4, NAME)
                cpu.mem_write(a, label)
                result = a
            elif rva == 0x5550:
                assert (a, b) == (NAME, PART)
                result = int(cpu.mem_read(a, len(label)) != cpu.mem_read(b, len(label)))
            elif rva == 0x510c:
                assert (a, c, d) == (21, REQUEST, 28)
                self.forwarded.append((b, *unpack('<II', cpu.mem_read(c, 8))))
                result = int(self.accept)
            elif rva == 0x514c:
                result = 1117
            else:
                raise AssertionError(hex(rva))
            cpu.reg_write(UC_ARM_REG_R0, result)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

        thunks = {0x5530, 0x5550, 0x510c, 0x514c}
        vm.hook_add(UC_HOOK_CODE, hook)
        assert self.call('OpenPartition', STORE, NAME, OUT) == 0 and self.word(OUT) == PART

    def word(self, ptr):
        return unpack('<I', self.vm.mem_read(ptr, 4))[0]

    def call(self, name, *args):
        vm = self.vm
        vm.reg_write(UC_ARM_REG_SP, STACK)
        vm.reg_write(UC_ARM_REG_LR, DONE)
        vm.mem_write(STACK, bytes(16))
        for i, arg in enumerate(args):
            vm.reg_write(UC_ARM_REG_R0+i, arg)
        vm.emu_start(self.base+self.names['PD_'+name], DONE, count=2000)
        assert vm.reg_read(UC_ARM_REG_PC) == DONE and vm.reg_read(UC_ARM_REG_SP) == STACK
        return vm.reg_read(UC_ARM_REG_R0)

    def info(self):
        self.vm.mem_write(OUT, bytes(128))
        assert self.call('GetPartitionInfo', STORE, NAME, OUT) == 0
        return self.word(OUT+0x60)

    def io(self, code, start=2, count=1, accept=True):
        self.accept = accept
        self.forwarded.clear()
        self.vm.mem_write(REQUEST, pack('<7I', start, count, 1, 0, 0, 0x25000, 512*count))
        result = self.call('DeviceIoControl', PART, code, REQUEST, 28)
        assert self.word(REQUEST) == start
        return result, self.forwarded.copy()


def require_protection(events, observed):
    """Reject incomplete startup evidence, even if a previous read-only bit survived."""
    requests = [['store', True]]
    for i in range(2):
        requests += [['open', i, True], ['query', i, 1], ['set', i, (0x12, 0x82)[i], 1]]
    if events != requests or observed != [0x12, 0x82]:
        raise ValueError('Incomplete simulated protection evidence')


def exercise(path):
    startup, image = module(path), driver(path)
    summary = {}
    # Lower-layer results are RAM stubs. Never issue these probes on a device.
    for initial in (0, 2, 0x10, 0x12, 0x80, 0x82):
        part = Partition(image, PARTS[0], initial)
        assert part.info() == initial
        for request in (READ, 2, WRITE, 3):
            is_write = request in (WRITE, 3)
            modern, legacy = (WRITE, 3) if is_write else (READ, 2)
            for start, count in [(COUNT, 1), (COUNT-1, 2)]:
                assert part.io(request, start, count) == (9, [])
            denied = is_write and initial & 2
            assert part.io(request, COUNT-1) == ((5, []) if denied else (0, [(modern, FIRST+COUNT-1, 1)]))
            assert part.io(request, accept=False) == ((5, []) if denied else
                (1117, [(modern, FIRST+2, 1), (legacy, FIRST+2, 1)]))
        part.changes.clear()
        assert part.call('SetPartitionAttrs', STORE, NAME, initial | 2) == 0
        assert part.changes == [(PART + 0x60, 4, initial | 2)]
        assert part.info() == initial | 2
        assert part.io(WRITE) == (5, [])
    summary['boundary_and_io_cases'] = 96
    # Replay captured successful attribute requests against the partition driver.
    # Each pass uses a fresh synthetic store. No persistence is assumed.
    stages = []
    for forced in (False, True):
        for faults, store in [*((f, True) for f in product(SETTINGS, repeat=2)), (('ok', 'ok'), False)]:
            for attempt in (0, 1):
                trace = boot(startup, {}, faults if not attempt else ('ok', 'ok'),
                             store if not attempt else True, forced=forced)
                assert trace[-1] == ['shell', RECOVERY if forced else SHELL, 1]
                steps = trace[:trace.index(['decision', int(forced)])]
                attrs = []
                for i, label in enumerate(PARTS):
                    part = Partition(image, label, (0x10, 0x82)[i])
                    for event in steps:
                        if event[:2] == ['set', i] and event[3]:
                            assert part.call('SetPartitionAttrs', STORE, NAME, event[2]) == 0
                    attrs.append(part.info())
                    assert part.io(READ) == (0, [(READ, FIRST+2, 1)])
                    assert part.io(WRITE) == ((5, []) if attrs[-1] & 2 else (0, [(WRITE, FIRST+2, 1)]))
                try:
                    require_protection(steps, attrs)
                    complete = True
                except ValueError:
                    complete = False
                assert complete == bool(attempt or (store and faults == ('ok', 'ok')))
                assert attrs == [0x12 if attempt or (store and faults[0] == 'ok') else 0x10, 0x82]
                stages.append(dict(forced=forced, attempt=attempt, faults=faults, store=store,
                                   simulated_attributes=attrs, complete_evidence=complete))
    summary['startup'] = stages
    # The nominal trace must not compensate for a stale readback, reordered
    # events, duplicates, missing records or truncated observations.
    nominal = boot(startup, {})
    good = nominal[:nominal.index(['decision', 0])]
    invalid = [(good, [0x10, 0x82]), (good, [0x12]), (good, [0x12, 0x80]),
               (good + good, [0x12, 0x82]), (good[::-1], [0x12, 0x82])]
    invalid += [(good[:i] + good[i+1:], [0x12, 0x82]) for i in range(len(good))]
    for steps, observed in invalid:
        try:
            require_protection(steps, observed)
        except ValueError:
            continue
        raise AssertionError('Incomplete observations accepted')
    summary['incomplete_or_stale_rejections'] = len(invalid)
    retries = []
    for force_next in (False, True):
        for fail_next in (False, True):
            files = {}
            first = boot(startup, files, store=False, forced=True, shell_fails=True)
            assert first[-3:] == [['copy_request'], ['shell', RECOVERY, 0], ['shell', SHELL, 0]]
            next_boot = boot(startup, files, forced=force_next, shell_fails=fail_next)
            requests = [event for event in next_boot if event[0] == 'shell']
            expected = [['shell', RECOVERY if force_next else SHELL, int(not fail_next)]]
            if force_next and fail_next:
                expected.append(['shell', SHELL, 0])
            assert requests == expected and not files
            retries.append(dict(forced_again=force_next, shell_fails=fail_next, requests=requests))
    summary['forced_retry'] = retries
    summary['forwarded_first'] = sum(r['simulated_attributes'][0] == 0x10 for r in stages if not r['attempt'])
    assert summary['forwarded_first'] == 26 and len(stages) == 68
    return summary


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    if not __debug__:
        parser.error('Assertions required')
    print(json.dumps(exercise(parser.parse_args().rom)))
