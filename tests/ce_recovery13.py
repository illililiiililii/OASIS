"""Offline .061 partition metadata requests. All sectors and API responses live in RAM."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack, unpack_from

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_LR

from ce_recovery10 import (driver, STORE, PART, NAME, STACK, DONE, READ, WRITE,
                           FIRST, COUNT, tables, calls, xip, inspect_rom, ROM_SHA256)

BUFFER = 0x28000


def check_requests(trusted_sha256, readback, transactions, status, memory_count):
    """Reject an incomplete or metadata-changing trace in a partition-preserving lab run."""
    if type(readback) is not bytes or len(readback) != 512 or readback[-2:] != b'\x55\xaa':
        raise ValueError('Missing consistent MBR readback')
    if sha256(readback).hexdigest() != trusted_sha256:
        raise ValueError('MBR changed')
    if memory_count != unpack_from('<I', readback, 458)[0]:
        raise ValueError('Partition cache disagrees with MBR')
    if type(status) is not int or status:
        raise ValueError('Operation failed or interrupted')
    if not isinstance(transactions, list) or not transactions or any(
            type(t) is not tuple or len(t) != 4 or not all(type(v) is int for v in t[:3])
            or t[:3] != (READ, 0, 1) or t[3] is not True for t in transactions):
        raise ValueError('Expected successful read-only MBR evidence')


def fixture():
    mbr = bytearray(512)
    for i, (first, size) in enumerate([(FIRST, COUNT), (FIRST+COUNT, 4096)]):
        mbr[450+16*i] = 12
        pack_into('<II', mbr, 454+16*i, first, size)
    mbr[-2:] = b'\x55\xaa'
    return bytes(mbr)


def module(path):
    base, parts, names = driver(path)
    assert [names[n] for n in ('PD_DeletePartition', 'PD_FormatPartition',
                                'PD_SetPartitionSize')] == [0x2378, 0x2644, 0x254c]
    data = path.read_bytes()
    assert sha256(data).hexdigest() == ROM_SHA256
    toc, read = inspect_rom(data, include_reader=True)
    core = next(r for r in toc['contents'] if r['name'].lower() == 'coredll.dll')
    core_base, core_parts, dirs = xip(core, read)
    symbols = tables(core_parts, dirs)[0]
    row = next(r for r in toc['contents'] if r['name'].lower() == 'mspart.dll')
    imports = tables(*xip(row, read)[1:])[1]
    thunks = calls(parts, base, imports)[1]
    assert [symbols[imports[thunks[k]][1]][1] for k in (0x512c, 0x513c, 0x515c)] == [
        'LocalFree', 'LocalAlloc', 'SetLastError']
    assert [symbols[imports[k][1]][1] for k in (0x6028, 0x6034)] == ['__rt_udiv', '__rt_urem64by64']
    math = {k: core_base + symbols[imports[k][1]][0] for k in (0x6028, 0x6034)}
    return base, parts, names, thunks, math, core_parts[0]


def replay(image, operation, mbr, request=COUNT-1, *, stage='ok', sectors_per_track=1,
           attrs=2, extended=False):
    base, parts, names, thunks, math, (_, core, _, core_addr) = image
    vm = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    vm.mem_map(base+0x1000, 0x7000)
    for rva, data, _, runtime in parts:
        assert runtime == base+rva
        vm.mem_write(runtime, data)
    vm.mem_map(core_addr, (len(core)+4095) & ~4095)
    vm.mem_write(core_addr, core)
    for slot, target in math.items():
        vm.mem_write(base+slot, pack('<I', target))
    vm.mem_map(STORE, 0x10000)
    label = 'Part00\0'.encode('utf-16le')
    vm.mem_write(NAME, label)
    vm.mem_write(PART, label)
    vm.mem_write(STORE+0x40, pack('<I', PART))
    vm.mem_write(STORE+0x18, pack('<I', 21))
    vm.mem_write(STORE+0x28, pack('<5I', FIRST+COUNT+4096, 512, 0, 16, sectors_per_track))
    vm.mem_write(PART+0x40, pack('<QQ', FIRST, unpack_from('<I', mbr, 458)[0]))
    vm.mem_write(PART+0x60, pack('<I', attrs))
    vm.mem_write(PART+0x68, pack('<Q', int(extended)))
    vm.mem_write(PART+0x74, pack('<I', STORE))
    vm.mem_write(PART+0x78, bytes([12]))
    vm.reg_write(UC_ARM_REG_SP, STACK)
    vm.reg_write(UC_ARM_REG_LR, DONE)
    for i, arg in enumerate((STORE, NAME, request & 0xffffffff, request >> 32)):
        vm.reg_write(UC_ARM_REG_R0+i, arg)
    requests = []
    errors = []
    persisted = mbr
    proposed = None

    def hook(cpu, addr, size, _):
        nonlocal persisted, proposed
        pc = addr-base
        if pc not in thunks:
            return
        a, b, c, d = [cpu.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        result = 0
        if pc == 0x5550:
            assert (a, b) == (NAME, PART)
        elif pc == 0x515c:
            errors.append(a)
        elif pc == 0x513c:
            assert (a, b) == (0x40, 512)
            result = 0 if stage == 'oom' else BUFFER
        elif pc == 0x512c:
            assert a == BUFFER
        elif pc == 0x510c:
            assert (a, d) == (21, 28)
            first, count, sg, _, _, buf, length = unpack('<7I', cpu.mem_read(c, 28))
            assert (first, count, sg, buf, length) == (0, 1, 1, BUFFER, 512)
            if b in (READ, 2):
                result = int(stage != 'read-fail')
                if result:
                    cpu.mem_write(buf, persisted)
            elif b in (WRITE, 3):
                proposed = bytes(cpu.mem_read(buf, length))
                result = int(stage in ('ok', 'ignored') or (stage == 'legacy' and b == 3))
                if (result and stage != 'ignored') or stage in ('lost-status', 'cut'):
                    persisted = proposed
                if stage == 'cut':
                    requests.append((b, first, count, None))
                    cpu.emu_stop()
                    return
            else:
                raise AssertionError(hex(b))
            requests.append((b, first, count, bool(result)))
        else:
            raise AssertionError(hex(pc))
        cpu.reg_write(UC_ARM_REG_R0, result)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    vm.hook_add(UC_HOOK_CODE, hook)
    vm.emu_start(base+names['PD_'+operation], DONE, count=5000)
    if stage == 'cut':
        assert vm.reg_read(UC_ARM_REG_PC) == base+0x510c
        status = None
    else:
        assert vm.reg_read(UC_ARM_REG_PC) == DONE and vm.reg_read(UC_ARM_REG_SP) == STACK
        status = vm.reg_read(UC_ARM_REG_R0)
    cached = unpack('<Q', vm.mem_read(PART+0x48, 8))[0]
    return status, requests, errors, cached, persisted, proposed


def run(path):
    image = module(path)
    mbr = fixture()
    pin = sha256(mbr).hexdigest()
    rows = {}
    check_requests(pin, mbr, [(READ, 0, 1, True)], 0, COUNT)
    for invalid in ([], None, [(READ, 0, 1, 1)], [(READ, 0, 1, False)], [(READ, 0, 1)],
                    [(READ, 0, 2, True)], [(READ, 1, 1, True)], [(READ, 0, 1, True), (WRITE, 0, 1, False)]):
        try:
            check_requests(pin, mbr, invalid, 0, COUNT)
        except ValueError:
            continue
        raise AssertionError('Incomplete evidence accepted')
    for operation in ('DeletePartition', 'FormatPartition'):
        for attrs in (2, 0x12, 0x82):
            rc, io, errors, cached, persisted, proposal = replay(image, operation, mbr, 6, attrs=attrs)
            assert (rc, io, errors, cached, persisted, proposal) == (5, [], [5], COUNT, mbr, None)
    for name, request, options in [
        ('shrink', COUNT-1, {}), ('grow', COUNT+1, {}), ('rounded', COUNT-1, dict(sectors_per_track=32)),
        ('extended', COUNT-1, dict(extended=True)), ('plain', COUNT-1, dict(attrs=0)),
        *((f, COUNT-1, dict(stage=f)) for f in ('read-fail', 'write-fail', 'legacy', 'lost-status', 'cut', 'oom', 'ignored'))
    ]:
        rc, io, errors, cached, persisted, proposal = replay(image, 'SetPartitionSize', mbr, request, **options)
        actual = unpack_from('<I', persisted, 458)[0]
        assert persisted[:446] == mbr[:446] and persisted[462:] == mbr[462:]
        try:
            check_requests(pin, persisted, io, rc, cached)
        except ValueError as exc:
            reason = str(exc)
        else:
            raise AssertionError(name)
        expected_rc = dict(extended=1168, oom=31, cut=None,
                           **{'read-fail': 31, 'write-fail': 31, 'lost-status': 31}).get(name, 0)
        expected_cache = COUNT if expected_rc else (COUNT if name == 'rounded' else request)
        expected_disk = (COUNT-1 if name == 'lost-status' else
                         COUNT if name == 'ignored' else expected_cache)
        assert (rc, cached, actual) == (expected_rc, expected_cache, expected_disk)
        expected_ops = {'extended': [], 'oom': [], 'read-fail': [READ, 2],
                        'write-fail': [READ, WRITE, 3], 'legacy': [READ, WRITE, 3],
                        'lost-status': [READ, WRITE, 3]}.get(name, [READ, WRITE])
        assert [t[0] for t in io] == expected_ops
        if name == 'grow':
            assert FIRST + actual > unpack_from('<I', persisted, 470)[0]
        if name == 'ignored':
            assert reason == 'Partition cache disagrees with MBR'
        if name in ('cut', 'lost-status'):
            # Pre-retry guard re-observes bytes rather than trusting the prior API return.
            try:
                check_requests(pin, persisted, [(READ, 0, 1, True)], 0, actual)
            except ValueError as exc:
                assert str(exc) == 'MBR changed'
            else:
                raise AssertionError('Reboot accepted a changed partition')
        rows[name] = dict(status=rc, calls=io, cache=cached, readback=actual, refusal=reason)
    # CHS-normalized MBR. A request which emits byte-identical data must still fail.
    canonical = replay(image, 'SetPartitionSize', mbr, COUNT)[4]
    rc, io, _, cached, readback, proposal = replay(image, 'SetPartitionSize', canonical, COUNT)
    assert proposal == readback == canonical and cached == COUNT and rc == 0
    try:
        check_requests(sha256(canonical).hexdigest(), readback, io, rc, cached)
    except ValueError as exc:
        assert str(exc) == 'Expected successful read-only MBR evidence'
        rows['same-content'] = dict(status=rc, calls=io, refusal=str(exc))
    else:
        raise AssertionError('Write attempt not detected')
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    if not __debug__:
        parser.error('Assertions required')
    print(json.dumps(run(parser.parse_args().rom)))
