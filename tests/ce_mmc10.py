"""Replay stock .061 moviDisk PIO on the PC MMC model. No physical media or guest."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import sys
from tempfile import TemporaryFile

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_LR

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from accel_inventory import expand, file_pe, xip, tables, calls
from phase1_rom import inspect_rom
from gd13my_recovery_preflight import ROM_SHA256
from gd13my_mmio import MMC_BASES, OmapSdMa, ReadOnlyHsMmc, SdMaIrq
from av10_io import inject

LBA = 160247
MMC = MMC_BASES[0]
CONTEXT, HOST, EVENT, LOCK, OUTPUT, LENGTH, TOP, END = range(0x20000, 0x28000, 0x1000)
PAYLOAD = bytes(range(256)) * 2
ERROR = 0x108001


def driver(path):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == ROM_SHA256
    toc, read = inspect_rom(data, include_reader=True)
    items = {r['name'].lower(): r for r in toc['contents']}
    core = tables(*xip(items['coredll.dll'], read)[1:])[0]
    row = items['movidisk.dll']
    binary = expand(read(row['stored_va'], row['packed'])[0], row['unpacked'])
    assert sha256(binary).hexdigest() == '36b3f76a8b92e37404e77a598f9821ed5461e002ca40d829b672878dec9eed38'
    base, parts, dirs = file_pe(binary)
    imports = tables(parts, dirs)[1]
    thunks = calls(parts, base, imports)[1]
    names = {a: core[imports[i][1]][1] for a, i in thunks.items() if imports[i][0].lower() == 'coredll.dll'}
    assert names[0xefec] == 'EnterCriticalSection' and names[0xefdc] == 'LeaveCriticalSection'
    return base, parts, names


class Probe:
    step = 1

    def __init__(self, file):
        self.card = ReadOnlyHsMmc(file, first_lba=LBA)
        self.card.state = 4
        self.events = []

    def record(self, name, **values):
        self.events.append((name, values))

    def submit(self, dma=False):
        self.card.write(0x104, 4, 0x10200)
        self.card.write(0x108, 4, LBA)
        self.card.write(0x10c, 4, (17 << 24) | (1 << 21) | int(dma))


def pio(image, probe, scenario, outer=False):
    card = probe.card
    base, parts, names = image
    vm = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    vm.mem_map(base, 0x20000)
    vm.mem_map(MMC, 0x1000)
    vm.mem_map(CONTEXT, 0x8000)
    for rva, data, _, _ in parts:
        vm.mem_write(base+rva, data)
    vm.mem_write(CONTEXT, pack('<4I', HOST, 0, 100, LOCK))
    vm.mem_write(HOST, pack('<I', MMC))
    vm.mem_write(HOST+0x20, pack('<I', EVENT))
    vm.mem_write(EVENT, pack('<3I', 0x1234879f, 83, 42))
    vm.mem_write(OUTPUT, b'X' * 512)
    vm.reg_write(UC_ARM_REG_SP, TOP)
    vm.reg_write(UC_ARM_REG_LR, END)
    vm.mem_write(0x27054, pack('<I', CONTEXT))
    for i, value in enumerate((0x27000 if outer else CONTEXT, OUTPUT, 512, LENGTH)):
        vm.reg_write(UC_ARM_REG_R0+i, value)
    visits, writes, errors = [], [], []
    depth = waits = done = batches = 0

    def mmio(cpu, action, addr, size, value, _):
        assert size == 4
        if action == UC_MEM_READ:
            cpu.mem_write(addr, pack('<I', card.read(addr-MMC, 4)))
        else:
            assert addr == MMC+0x130
            writes.append(value)
            card.write(addr-MMC, 4, value)

    def code(cpu, pc, size, _):
        nonlocal depth, waits, done, batches
        rva = pc-base
        if rva == 0x121b0:
            batches += 1
            if batches == 3:
                cpu.emu_stop()
        if rva == 0x150c0:
            if scenario == 'late-tc' and not visits:
                card.set_status(card.TC)
            visits.append((card.read(0x130, 4), depth))
            if len(visits) == 8:
                cpu.emu_stop()
        if rva not in names:
            return
        name = names[rva]
        a, b, c = [cpu.reg_read(UC_ARM_REG_R0+i) for i in range(3)]
        result = 0
        if name == 'EnterCriticalSection':
            assert a == LOCK
            depth += 1
        elif name == 'LeaveCriticalSection':
            assert a == LOCK and depth
            depth -= 1
        elif name == '__rt_udiv':
            assert (a, b) == (512, 512)
            result = 1
        elif name == 'WaitForSingleObject':
            assert (a, b) == (42, 100) and depth == 1
            waits += 1
            if not card.irq_pending() or (scenario == 'late-timeout' and waits > 1):
                result = 258
        elif name == 'InterruptDone':
            assert a == 83
            done += 1
        elif name == 'NKDbgPrintfW':
            if rva == 0xef7c and b == base+0xa66c:
                errors.append(c)
        elif name != 'GetTickCount':
            raise AssertionError((name, hex(pc)))
        cpu.reg_write(UC_ARM_REG_R0, result)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    vm.hook_add(UC_HOOK_CODE, code)
    vm.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, mmio, begin=MMC, end=MMC+0xfff)
    vm.emu_start(base+(0x12138 if outer else 0x15380), END, count=10000)
    pc = vm.reg_read(UC_ARM_REG_PC)
    returned = pc == END
    assert returned or pc in (base+0x150c0, base+0x121b0), hex(pc)
    return dict(returned=returned, batches=batches, result=hex(vm.reg_read(UC_ARM_REG_R0)) if returned else None,
                output=bytes(vm.mem_read(OUTPUT, 512)) == PAYLOAD,
                untouched=bytes(vm.mem_read(OUTPUT, 512)) == b'X' * 512,
                bytes_out=int.from_bytes(vm.mem_read(LENGTH, 4), 'little'), waits=waits,
                irq_done=done, depth=depth, loops=visits, recv_logs=errors, writes=writes)


def dma_case(f, retry):
    probe = inject(Probe, LBA, 'short')(f)
    card = probe.card
    card.write(0x134, 4, card.DTO)
    card.write(0x138, 4, card.DTO)
    memory = []
    port = MMC + 0x120
    dma = OmapSdMa(card, port, (lambda addr, size: (addr, size) == (OUTPUT, 512),
                               None, lambda addr, data: memory.append((addr, data))))
    irq = SdMaIrq(dma, 0)
    dma.write(0x18, 4, 1)
    for offset, value in [(8, 0x38), (16, 2), (20, 128), (24, 1), (28, port),
                          (32, OUTPUT), (0, 0x4000 | dma.ENABLE)]:
        dma.write(dma.CHANNEL + offset, 4, value)
    probe.submit(True)
    for _ in range(8):
        dma.service()
    assert card.read(0x130, 4) == ERROR and card.irq_pending()
    assert not card.dma_enabled and dma.enabled == {dma.CHANNEL}
    assert not memory and not irq.irq_pending() and dma.transfers == 0
    card.write(0x130, 4, card.DTO)
    assert not card.irq_pending() and card.read(0x130, 4) == card.CC | card.ERRI
    card.write(0x130, 4, 0xffffffff)
    assert card.read(0x130, 4) == 0
    if not retry:
        dma.write(dma.CHANNEL, 4, 0)
    probe.submit(True)
    dma.service()
    assert bool(irq.irq_pending()) == retry and card.commands[17] == 2
    assert not dma.enabled and dma.transfers == int(retry)
    assert memory == ([(OUTPUT, PAYLOAD)] if retry else [])
    assert not card.overlay
    return dict(dma_transfers=dma.transfers, dma_irq=irq.irq_pending(),
                stat=hex(card.read(0x130, 4)))


def run(path):
    image = driver(path)
    out = {}
    with TemporaryFile() as f:
        f.write(PAYLOAD)
        f.flush()
        for scenario in ('control', 'signaled', 'timeout', 'late-timeout',
                         'outer-control', 'outer-timeout', 'outer-signaled', 'dto-plus-tc', 'late-tc'):
            probe = inject(Probe, LBA, 'control' if scenario.endswith('control') else 'short')(f)
            card = probe.card
            card.write(0x134, 4, card.DTO)
            card.write(0x138, 4, 0 if scenario.endswith('timeout') and scenario != 'late-timeout' else card.DTO)
            probe.submit()
            if not scenario.endswith('control'):
                assert card.read(0x130, 4) == ERROR and not card.payload
            if scenario == 'dto-plus-tc':
                card.set_status(card.TC)
            out[scenario] = pio(image, probe, scenario, scenario.startswith('outer-'))
            assert card.commands[17] == 1 and not card.overlay
            row = out[scenario]
            if scenario.endswith('control'):
                assert row['result'] == '0x0' and row['output'] and row['bytes_out'] == 512
                assert not row['depth'] and row['writes'] == [33, 2] and not row['recv_logs']
            elif scenario in ('signaled', 'outer-signaled', 'late-timeout'):
                assert not row['returned'] and row['loops'] == [(ERROR, 1)] * 8
                assert row['recv_logs'] == [ERROR] and not row['writes'] and not row['bytes_out']
                assert row['irq_done'] == (1 if scenario == 'late-timeout' else 8)
            elif scenario == 'timeout':
                assert row['result'] == '0x8000044c' and row['recv_logs'] == [ERROR] and not row['depth']
            elif scenario == 'outer-timeout':
                assert not row['returned'] and row['batches'] == 3 and row['waits'] == 6
                assert row['recv_logs'] == [ERROR] * 6 and not row['depth']
            elif scenario == 'dto-plus-tc':
                assert not row['returned'] and row['loops'] == [(0, 1)] * 8 and not row['output']
            elif scenario == 'late-tc':
                assert row['result'] == '0x0' and row['bytes_out'] == 512 and not row['output']
                assert row['recv_logs'] == [ERROR] and card.bytes_read == 0 and row['untouched']
        out['dma-retained'] = dma_case(f, True)
        out['dma-disabled'] = dma_case(f, False)
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    if not __debug__:
        parser.error('Assertions required')
    print(json.dumps(run(parser.parse_args().rom)))
