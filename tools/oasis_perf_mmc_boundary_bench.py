"""Compare actual virtual MMC FIFO paths in a synthetic Unicorn ARM loop."""
import argparse
import hashlib
import json
import os
import statistics
import struct
import tempfile
import time
from pathlib import Path

from unicorn import UC_ARCH_ARM, UC_MODE_ARM, Uc
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R3
from gd13my_block_clock import NO_DEADLINE, install_block_clock
from gd13my_mmio import ReadOnlyHsMmc


def trial(native_fifo, data):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x1000, 0x1000)
    cpu.mem_map(0x10000, len(data))
    cpu.mem_write(0x1000, struct.pack('<4I', 0xe5902000, 0xe4812004, 0xe2533001, 0x1afffffb))
    clock = install_block_clock(cpu, lambda *_: None)
    if clock is None:
        raise RuntimeError('native clock DLL unavailable')
    clock.service_at = NO_DEADLINE
    counts = {'reads': 0, 'writes': 0}
    with tempfile.TemporaryFile() as image:
        image.write(bytes(512))
        image.flush()
        mmc = ReadOnlyHsMmc(image)

        def read(_cpu, offset, size, _data):
            counts['reads'] += 1
            return mmc.read(offset, size)

        def write(_cpu, offset, size, value, _data):
            counts['writes'] += 1
            mmc.write(offset, size, value)

        if native_fifo:
            fifo = clock.map_mmc(cpu, 0x4809c000, 4096, read, write, None)
            if fifo is None:
                raise RuntimeError('native MMC helper unavailable')
            mmc.attach_fifo(fifo)
        else:
            cpu.mmio_map(0x4809c000, 4096, read, None, write, None)
        mmc.payload = data
        cpu.reg_write(UC_ARM_REG_R0, 0x4809c120)
        cpu.reg_write(UC_ARM_REG_R1, 0x10000)
        cpu.reg_write(UC_ARM_REG_R3, len(data) // 4)
        start_wall, start_cpu = time.perf_counter(), time.process_time()
        cpu.emu_start(0x1000, 0x1010, count=len(data) + 1)
        wall, process = time.perf_counter() - start_wall, time.process_time() - start_cpu
        actual = bytes(cpu.mem_read(0x10000, len(data)))
        if actual != data or mmc.bytes_read != len(data) or mmc.payload:
            raise AssertionError('FIFO content or ownership mismatch')
        status = mmc.read(0x130, 4)
        if status & (mmc.TC | mmc.BRR) != (mmc.TC | mmc.BRR):
            raise AssertionError('missing sector or transfer completion')
        return {'wall_s': wall, 'cpu_s': process, 'mmio_callbacks': counts,
                'bytes_read': mmc.bytes_read, 'status': status,
                'sha256': hashlib.sha256(actual).hexdigest()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dll', type=Path, required=True)
    args = parser.parse_args()
    os.environ['GD13MY_CLOCK_DLL'] = str(args.dll.resolve())
    data = bytes(index % 251 for index in range(256 * 1024))
    runs = []
    for index in range(3):
        order = (False, True) if index % 2 == 0 else (True, False)
        rows = {('native' if mode else 'python'): trial(mode, data) for mode in order}
        if rows['native']['sha256'] != rows['python']['sha256']:
            raise AssertionError('output mismatch')
        runs.append(rows)
    print(json.dumps({'scope': 'prefilled synthetic MMC FIFO; excludes storage and real guest',
                      'dll_sha256': hashlib.file_digest(args.dll.open('rb'), 'sha256').hexdigest(),
                      'runs': runs, 'median_wall_s': {mode: statistics.median(r[mode]['wall_s'] for r in runs)
                                                     for mode in ('python', 'native')}}, indent=2))


if __name__ == '__main__':
    main()
