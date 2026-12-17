"""Isolated ARM/MMIO comparison; does not start WinCE or touch device images."""
import argparse
import json
import statistics
import struct
from time import perf_counter, process_time

from gd13my_block_clock import install_block_clock
from gd13my_mmio import DebugUart
from unicorn import UC_ARCH_ARM, UC_MODE_ARM, Uc
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R2, UC_ARM_REG_R3


def sample(native, count):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    services = []
    def service(_cpu, address, size, _data):
        services.append((address, size, clock.units))
        clock.service_at = clock.units + 1024
    clock = install_block_clock(cpu, service)
    if clock is None or not hasattr(clock.library, 'gd13my_uart3_read'):
        raise RuntimeError('experimental native block-clock DLL is required')
    clock.service_at = 1024
    cpu.mem_map(0x1000, 0x1000)
    cpu.mem_write(0x1000, struct.pack('<3I', 0xe5902044, 0xe2533001, 0x1afffffc))
    uart, python_reads = DebugUart(), [0]
    uart.write(0x44, 4, 0x12345678)
    def read(_cpu, offset, width, _target):
        python_reads[0] += 1
        return uart.read(offset, width)
    def write(_cpu, offset, width, value, _target):
        uart.write(offset, width, value)
    if native:
        state = clock.map_uart3_experiment(cpu, 0x49020000, 4096, read, write, None, uart)
    else:
        state = None
        cpu.mmio_map(0x49020000, 4096, read, None, write, None)
    cpu.reg_write(UC_ARM_REG_R0, 0x49020000)
    cpu.reg_write(UC_ARM_REG_R3, count)
    start, cpu_start = perf_counter(), process_time()
    cpu.emu_start(0x1000, 0x100c, count=count * 4)
    wall, cpu_time = perf_counter() - start, process_time() - cpu_start
    return {'wall_seconds': wall, 'process_cpu_seconds': cpu_time,
            'last_value': cpu.reg_read(UC_ARM_REG_R2), 'remaining': cpu.reg_read(UC_ARM_REG_R3),
            'clock_units': clock.units, 'services': services,
            'python_reads': python_reads[0], 'native_reads': state.reads if state else 0}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--count', type=int, default=100000)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    if args.count <= 0:
        parser.error('count must be positive')
    rows = []
    for native in (False, True, True, False, False, True):
        result = sample(native, args.count)
        result['native'] = native
        rows.append(result)
    reference = rows[0]
    for row in rows:
        if any(row[k] != reference[k] for k in ('last_value', 'remaining', 'clock_units', 'services')):
            raise RuntimeError('register, clock or service-order mismatch')
        if row['remaining'] or row['python_reads'] + row['native_reads'] != args.count:
            raise RuntimeError('incomplete execution or counter mismatch')
    summary = {('native' if native else 'baseline'): {
        'median_wall_seconds': statistics.median(x['wall_seconds'] for x in rows if x['native'] == native),
        'median_cpu_seconds': statistics.median(x['process_cpu_seconds'] for x in rows if x['native'] == native)}
        for native in (False, True)}
    with open(args.out, 'w', encoding='utf-8') as out:
        json.dump({'count': args.count, 'rows': rows, 'summary': summary}, out, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
