"""Synthetic Unicorn clock/histogram overhead; no WinCE performance claim."""
import argparse
import json
from pathlib import Path
import struct
from statistics import median
from time import perf_counter
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0
from gd13my_block_clock import BlockClock
from oasis_fat_block_histogram import BASE, FatBlockHistogram


def run(library, count, enabled):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(BASE, 0x1000)
    cpu.mem_write(BASE, struct.pack('<II', 0xe2800001, 0xeafffffd))
    callbacks = [0]
    def service(engine, address, size, opaque):
        callbacks[0] += 1
        clock.service_at = clock.units + 1024
    clock = BlockClock(cpu, service, library)
    histogram = FatBlockHistogram(clock.library) if enabled is not None else None
    if histogram:
        histogram.enable(enabled)
    start = perf_counter()
    cpu.emu_start(BASE, 0, count=count)
    elapsed = perf_counter() - start
    if histogram:
        histogram.enable(False)
        report = histogram.report()
        if bool(report['total']) != enabled:
            raise ValueError('histogram enabled state mismatch')
    return {'elapsed_s': elapsed, 'r0': cpu.reg_read(UC_ARM_REG_R0),
            'units': clock.units, 'service_calls': callbacks[0]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--histogram', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--count', type=int, default=1000000)
    args = parser.parse_args()
    if args.count < 1:
        parser.error('count must be positive')
    specs = {'original': (args.original, None), 'disabled': (args.histogram, False),
             'enabled': (args.histogram, True)}
    rows = []
    for order in (('original', 'disabled', 'enabled'), ('enabled', 'disabled', 'original'),
                  ('disabled', 'original', 'enabled')):
        for name in order:
            result = run(*specs[name][:1], args.count, specs[name][1])
            rows.append({'mode': name, **result})
    states = {(r['r0'], r['units'], r['service_calls']) for r in rows}
    if len(states) != 1:
        raise ValueError('synthetic state or service counts changed')
    medians = {name: median(r['elapsed_s'] for r in rows if r['mode'] == name) for name in specs}
    with args.out.open('x', encoding='utf-8') as out:
        json.dump({'scope': 'synthetic Unicorn ARM loop; not WinCE or full observer overhead',
                   'instructions_per_run': args.count, 'runs': rows, 'median_s': medians}, out, indent=2)


if __name__ == '__main__':
    main()
