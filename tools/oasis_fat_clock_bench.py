"""Compare a stock ARM extent with/without C block-clock bookkeeping.

FAT lookup and locks are test doubles. The clock service is disabled; this is
not a WinCE or IRQ-timing test, and must not be used to justify disabling it.
"""
import argparse
import json
from pathlib import Path
from statistics import median
import struct
from time import perf_counter

import phase1_rom
from av9_cost import setup
from gd13my_block_clock import NO_DEADLINE, install_block_clock
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--firmware-root', type=Path, required=True)
    p.add_argument('--decoder-repo', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--count', type=int, default=50000)
    args = p.parse_args()
    if not 1 <= args.count <= 700000:
        p.error('count must be 1..700000')
    phase1_rom.ROOT = args.decoder_repo
    first, cluster_size = 2, 4096
    table = bytearray((args.count + first + 1) * 4)
    for i in range(args.count):
        value = first + i + 1 if i + 1 < args.count else 0x0fffffff
        struct.pack_into('<I', table, (first + i) * 4, value)
    table = bytes(table)
    cpus = [setup(args.firmware_root), setup(args.firmware_root)]
    clock = install_block_clock(cpus[1], lambda *_: None)
    if clock is None:
        raise RuntimeError('native block-clock DLL is required')
    clock.service_at = NO_DEADLINE

    def run(which):
        cpu = cpus[which]
        cpu.mem_write(0x1000000, table)
        cpu.mem_write(0x510028, bytes(256))
        for offset, value in ((0x34, first), (0x38, 1), (0x28, cluster_size)):
            cpu.mem_write(0x510000 + offset, struct.pack('<I', value))
        for address, value in ((0x520030, 12), (0x520034, cluster_size)):
            cpu.mem_write(address, struct.pack('<I', value))
        for reg, value in ((UC_ARM_REG_R0, 0x510000), (UC_ARM_REG_LR, 0x580000),
                           (UC_ARM_REG_SP, 0x760000)):
            cpu.reg_write(reg, value)
        before = clock.units if which else 0
        start = perf_counter()
        cpu.emu_start(0xc02ce8f0, 0x580000, timeout=30000000)
        elapsed = perf_counter() - start
        state = bytes(cpu.mem_read(0x510028, 20))
        if (cpu.reg_read(UC_ARM_REG_PC) != 0x580000 or cpu.reg_read(UC_ARM_REG_R0) != 0 or
                struct.unpack_from('<I', state, 16)[0] != args.count or
                struct.unpack_from('<Q', state)[0] != args.count * cluster_size):
            raise RuntimeError('extent result does not match the requested chain')
        return elapsed, state, clock.units - before if which else None

    samples = {'baseline': [], 'clock': []}
    units = []
    for order in ((0, 1), (1, 0), (0, 1)):
        results = {mode: run(mode) for mode in order}
        if results[0][1] != results[1][1]:
            raise RuntimeError('extent states differ')
        samples['baseline'].append(results[0][0])
        samples['clock'].append(results[1][0])
        units.append(results[1][2])
    with args.out.open('x', encoding='utf-8') as out:
        json.dump({'scope': 'isolated stock extent, RAM lookup, no-op locks, no clock services',
                   'clusters': args.count, 'samples_s': samples, 'clock_units': units,
                   'median_s': {key: median(value) for key, value in samples.items()}}, out, indent=2)


if __name__ == '__main__':
    main()
