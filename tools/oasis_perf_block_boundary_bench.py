"""Small Unicorn boundary-cost experiment; no firmware, peripherals, or guest."""
import argparse
import hashlib
import json
import os
import statistics
import struct
import time
from pathlib import Path

from unicorn import UC_ARCH_ARM, UC_HOOK_BLOCK, UC_MODE_ARM, Uc
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0
from gd13my_block_clock import install_block_clock


def trial(mode, iterations, interval):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x1000, 0x1000)
    # subs r0,r0,#1; bne 0x1000. Each iteration executes one two-instruction block.
    cpu.mem_write(0x1000, struct.pack('<II', 0xe2500001, 0x1afffffd))
    cpu.reg_write(UC_ARM_REG_R0, iterations)
    units = [0]
    deadline = [interval]
    events = []
    block_calls = [0]
    native = None
    if mode == 'python':
        def hook(_cpu, address, size, _data):
            block_calls[0] += 1
            units[0] += size // 4
            if units[0] >= deadline[0]:
                events.append((units[0], address, size))
                deadline[0] = units[0] + interval
        cpu.hook_add(UC_HOOK_BLOCK, hook)
    elif mode == 'native':
        def service(_cpu, address, size, _data):
            block_calls[0] += 1
            events.append((native.units, address, size))
            native.service_at = native.units + interval
        native = install_block_clock(cpu, service)
        if native is None:
            raise RuntimeError('native clock DLL unavailable')
        native.service_at = interval
    wall = time.perf_counter()
    process = time.process_time()
    cpu.emu_start(0x1000, 0x1008, count=iterations * 2 + 1)
    result = {'wall_s': time.perf_counter() - wall, 'cpu_s': time.process_time() - process,
              'r0': cpu.reg_read(UC_ARM_REG_R0), 'pc': cpu.reg_read(UC_ARM_REG_PC),
              'units': native.units if native is not None else units[0],
              'python_callbacks': block_calls[0], 'service_events': events}
    if result['r0'] != 0 or result['pc'] != 0x1008:
        raise AssertionError(result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dll', type=Path, required=True)
    parser.add_argument('--iterations', type=int, default=200000)
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--interval', type=int, default=1024)
    args = parser.parse_args()
    if args.iterations < 1 or args.repeats < 1 or args.interval < 1:
        parser.error('iterations, repeats and interval must be positive')
    os.environ['GD13MY_CLOCK_DLL'] = str(args.dll.resolve())
    rounds = []
    for index in range(args.repeats):
        modes = ('none', 'python', 'native') if index % 2 == 0 else ('native', 'python', 'none')
        data = {mode: trial(mode, args.iterations, args.interval) for mode in modes}
        if (data['python']['units'], data['python']['service_events']) != (
                data['native']['units'], data['native']['service_events']):
            raise AssertionError('native and Python service schedule differ')
        for value in data.values():
            value['service_count'] = len(value.pop('service_events'))
        rounds.append(data)
    print(json.dumps({'scope': 'synthetic ARM loop, no devices or guest; not system speed',
                      'dll_sha256': hashlib.file_digest(args.dll.open('rb'), 'sha256').hexdigest(),
                      'iterations': args.iterations, 'interval': args.interval, 'rounds': rounds,
                      'median_wall_s': {mode: statistics.median(x[mode]['wall_s'] for x in rounds)
                                        for mode in ('none', 'python', 'native')}}, indent=2))


if __name__ == '__main__':
    main()
