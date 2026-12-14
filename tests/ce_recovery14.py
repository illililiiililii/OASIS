"""Replay .061 partition removal using a synthetic MBR and RAM-only request log."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from struct import pack, unpack, unpack_from
from pathlib import Path

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_LR

from ce_recovery10 import xip, tables, inspect_rom, ROM_SHA256
from ce_mmc10 import driver as movi
from ce_recovery13 import module, fixture, STORE, PART, NAME, STACK, DONE, BUFFER, READ, WRITE, FIRST, COUNT

RANGE = 0x71c4c
NEXT = PART + 0x200
LIMIT = FIRST + COUNT + 4096


def prepare(image, args):
    vm = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    base, sections = image[:2]
    vm.mem_map(base, 0x20000)
    for offset, data, _, loaded in sections:
        assert base + offset == loaded
        vm.mem_write(loaded, data)
    vm.mem_map(STORE, 0x10000)
    vm.reg_write(UC_ARM_REG_SP, STACK)
    vm.reg_write(UC_ARM_REG_LR, DONE)
    for i, arg in enumerate(args):
        vm.reg_write(UC_ARM_REG_R0 + i, arg)
    return vm


def result(vm):
    assert vm.reg_read(UC_ARM_REG_PC) == DONE and vm.reg_read(UC_ARM_REG_SP) == STACK
    return vm.reg_read(UC_ARM_REG_R0)


def range_request(image, payload, ready=True, limit=LIMIT):
    """Run moviDisk's dispatcher with a synthetic initialized storage object."""
    base, _, imports = image
    assert base == 0x10000000 and len(payload) == 12
    vm = prepare(image, (STORE, RANGE, BUFFER, len(payload)))
    vm.mem_write(STORE, pack('<I', 0xafb72d9c))
    vm.mem_write(STORE + 0x20, pack('<I', limit))
    vm.mem_write(STORE + 0x40, pack('<I', int(ready)))
    vm.mem_write(BUFFER, payload)
    vm.mem_write(base + 0x186b0, bytes(4))  # debug mask in RAM
    events, errors, writes = [], [], []

    def observe(cpu, pc, size, data):
        rva = pc - base
        if rva in (0xeb64, 0xee64, 0xdc28, 0xdc88, 0xeca0):
            events.append(rva)
        if rva in imports:
            assert imports[rva] in ('NKDbgPrintfW', 'SetLastError'), imports[rva]
            if imports[rva] == 'SetLastError':
                errors.append(cpu.reg_read(UC_ARM_REG_R0))
            cpu.reg_write(UC_ARM_REG_R0, 0)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
        else:
            assert (0xea10 <= rva <= 0xeedc or 0xde38 <= rva <= 0xdeb0 or
                    0x15ca0 <= rva <= 0x15ca8 or 0xdc28 <= rva <= 0xdc8c), hex(rva)

    vm.hook_add(UC_HOOK_CODE, observe)
    vm.hook_add(UC_HOOK_MEM_WRITE, lambda cpu, kind, address, size, value, data:
                writes.append((address, size)))
    vm.emu_start(base + 0xea10, DONE, count=500)
    rc = result(vm)
    assert events == [0xeb64, 0xee64, 0xdc28, 0xdc88] + ([0xeca0] if rc else [])
    assert all(STACK - 128 <= a and a + n <= STACK + 16 for a, n in writes)
    assert (rc, errors) in ((0, [27]), (1, []))
    return rc


def remove(image, lower, initial, protected, fault):
    """Only the synthetic first primary partition is selected. Never use a disk handle."""
    base, _, names, thunks = image[:4]
    vm = prepare(image, (STORE, NAME))
    _, core, _, start = image[5]
    vm.mem_map(start, (len(core) + 4095) & ~4095)
    vm.mem_write(start, core)
    for slot, target in image[4].items():
        vm.mem_write(base + slot, pack('<I', target))
    label = 'Part00\0'.encode('utf-16le')
    vm.mem_write(NAME, label)
    vm.mem_write(PART, label)
    vm.mem_write(STORE + 0x14, pack('<II', 2, 21))
    vm.mem_write(STORE + 0x28, pack('<5I', LIMIT, 512, 0, 16, 1))
    vm.mem_write(STORE + 0x40, pack('<I', PART))
    vm.mem_write(PART + 0x40, pack('<QQ', FIRST, COUNT))
    vm.mem_write(PART + 0x60, pack('<I', 0x12 if protected else 0x10))
    vm.mem_write(PART + 0x70, pack('<II', NEXT, STORE))
    vm.mem_write(PART + 0x78, bytes([12]))
    vm.mem_write(NEXT, 'Part01\0'.encode('utf-16le'))
    vm.mem_write(NEXT + 0x40, pack('<QQ', FIRST + COUNT, 4096))
    disk = initial
    requests, errors, frees = [], [], []
    cut = False
    response = None

    def observe(cpu, pc, size, data):
        nonlocal disk, cut, response
        offset = pc - base
        if offset not in thunks:
            return
        a, b, c, d = (cpu.reg_read(UC_ARM_REG_R0 + i) for i in range(4))
        rc = 0
        if offset == 0x5550:  # _wcsicmp
            assert (a, b) == (NAME, PART)
        elif offset == 0x515c:
            errors.append(a)
        elif offset == 0x513c:
            assert (a, b) == (0x40, 512)
            rc = 0 if fault == 'oom' else BUFFER
        elif offset == 0x512c:
            assert a in (BUFFER, PART) and a not in frees
            frees.append(a)
        elif offset == 0x5580:
            assert (a, b, c) == (BUFFER+446, BUFFER+462, 16)
            cpu.mem_write(a, bytes(cpu.mem_read(b, c)))
            rc = a
        elif offset == 0x5520:
            assert (a, b, c) == (BUFFER+462, 0, 16)
            cpu.mem_write(a, bytes(c))
            rc = a
        elif offset == 0x510c:
            assert a == 21
            requests.append(b)
            if b == RANGE:
                assert d == 12 and cpu.reg_read(UC_ARM_REG_LR) == base + 0x3814
                payload = bytes(cpu.mem_read(c, d))
                assert unpack('<III', payload) == (12, FIRST, COUNT)
                rc = range_request(lower, payload, fault != 'offline',
                                   FIRST + COUNT - 1 if fault == 'capacity' else LIMIT)
                response = rc
                assert rc == int(fault not in ('offline', 'capacity'))
                if fault == 'after-range':
                    cut = True
            else:
                assert d == 28
                lba, count, sg, _, _, buf, n = unpack('<7I', cpu.mem_read(c, d))
                assert (lba, count, sg, buf, n) == (0, 1, 1, BUFFER, 512)
                if b in (READ, 2):
                    rc = int(fault != 'read')
                    if rc:
                        cpu.mem_write(BUFFER, disk)
                else:
                    assert b in (WRITE, 3)
                    proposal = bytes(cpu.mem_read(BUFFER, 512))
                    assert proposal == initial[:446] + initial[462:478] + bytes(16) + initial[478:]
                    rc = int(fault not in ('fail', 'lost') and not (fault == 'legacy' and b == WRITE))
                    if fault == 'before':
                        cut = True
                    elif fault == 'partial':
                        disk = proposal[:462] + initial[462:]
                        cut = True
                    elif (rc and fault != 'ignored') or fault == 'lost':
                        disk = proposal
                        cut = fault == 'after'
            if cut:
                cpu.emu_stop()
                return
        else:
            raise AssertionError(hex(offset))
        cpu.reg_write(UC_ARM_REG_R0, rc)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    vm.hook_add(UC_HOOK_CODE, observe)
    vm.emu_start(base + names['PD_DeletePartition'], DONE, count=3000)
    rc = None if cut else result(vm)
    if cut:
        assert vm.reg_read(UC_ARM_REG_PC) == base + 0x510c
    count, = unpack('<I', vm.mem_read(STORE + 0x14, 4))
    head, = unpack('<I', vm.mem_read(STORE + 0x40, 4))
    assert (count, head, PART in frees) == ((1, NEXT, True) if rc == 0 else (2, PART, False))
    assert errors == ([5] if protected else [31] if fault == 'stale' else [])
    sectors = [unpack_from('<II', disk, 454 + i * 16) for i in range(2)]
    return dict(status=rc, requests=requests, range_response=response, cache=count, entries=sectors,
                unchanged=disk == initial, matches_pin=disk == fixture()), disk


def run(path):
    image, lower = module(path), movi(path)
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == ROM_SHA256
    toc, read = inspect_rom(raw, include_reader=True)
    modules = {m['name'].lower(): m for m in toc['contents'] if m['kind'] == 'module'}
    core = tables(*xip(modules['coredll.dll'], read)[1:])[0]
    imports = tables(*xip(modules['mspart.dll'], read)[1:])[1]
    for offset, name in [(0x5520, 'memset'), (0x5580, 'memcpy')]:
        lib, ordinal = imports[image[3][offset]]
        assert lib.lower() == 'coredll.dll' and core[ordinal][1] == name
    assert lower[2][0xef9c] == 'SetLastError' and lower[2][0xef7c] == 'NKDbgPrintfW'
    original = fixture()
    expected = original[:446] + original[462:478] + bytes(16) + original[478:]
    partial = expected[:462] + original[462:]
    normal = [READ, WRITE, RANGE]
    rows = {}
    for case, status, requests, saved in (
            ('protected', 5, [], original),
            ('oom', 31, [], original),
            ('read', 31, [READ, 2], original),
            ('fail', 31, [READ, WRITE, 3], original),
            ('ok', 0, normal, expected),
            ('legacy', 0, [READ, WRITE, 3, RANGE], expected),
            ('offline', 0, normal, expected),
            ('capacity', 0, normal, expected),
            ('lost', 31, [READ, WRITE, 3], expected),
            ('before', None, [READ, WRITE], original),
            ('after', None, [READ, WRITE], expected),
            ('partial', None, [READ, WRITE], partial),
            ('after-range', None, normal, expected),
            ('ignored', 0, normal, original)):
        row, disk = remove(image, lower, original, case == 'protected', case)
        assert (row['status'], row['requests'], disk) == (status, requests, saved)
        rows[case] = row
        if case in ('lost', 'after', 'partial', 'after-range'):
            retry, observed = remove(image, lower, disk, False, 'stale')
            assert retry['status'] == 31 and retry['requests'] == [READ] and observed == disk
            assert retry['unchanged'] and not retry['matches_pin']
            rows[case + '-stale'] = retry

    # Cache still describes the prior length. No protection, length changed on media.
    shorter = original[:458] + pack('<I', COUNT - 1) + original[462:]
    row, disk = remove(image, lower, shorter, False, 'mismatch')
    assert row['status'] == 0 and row['requests'] == normal and disk == expected
    rows['mismatch'] = row
    return rows


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    if not __debug__:
        parser.error('Assertions required')
    print(json.dumps(run(parser.parse_args().rom)))
