"""Isolated stock ARM extent code with synthetic contiguous FAT geometries.

The FAT lookup and locks are RAM/no-op doubles from av9_cost.setup. This is
not an emulator boot, a real disk, or a suggested stock image modification.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
from time import perf_counter, process_time

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP

from av9_cost import setup


def run(root, size=1_143_225_932, repeats=3):
    if not __debug__:
        raise ValueError('av9_cost stock-code verification requires assertions enabled')
    cpu = setup(root)
    obj, fat_address, initial_cluster = 0x510000, 0x1000000, 2
    results = []
    for repeat in range(repeats):
        for cluster_bytes in ((4096, 32768) if repeat % 2 == 0 else (32768, 4096)):
            count = (size + cluster_bytes - 1) // cluster_bytes
            table = bytearray((count + initial_cluster + 1) * 4)
            for index in range(count):
                cluster = initial_cluster + index
                value = cluster + 1 if index + 1 < count else 0x0fffffff
                struct.pack_into('<I', table, cluster * 4, value)
            cpu.mem_write(fat_address, bytes(table))
            cpu.mem_write(obj + 0x28, bytes(256))
            for offset, value in ((0x34, initial_cluster), (0x38, 1), (0x28, cluster_bytes)):
                cpu.mem_write(obj + offset, struct.pack('<I', value))
            for addr, value in ((0x520030, cluster_bytes.bit_length() - 1),
                                (0x520034, cluster_bytes)):
                cpu.mem_write(addr, struct.pack('<I', value))
            cpu.reg_write(UC_ARM_REG_R0, obj)
            cpu.reg_write(UC_ARM_REG_LR, 0x580000)
            cpu.reg_write(UC_ARM_REG_SP, 0x760000)
            wall, thread = perf_counter(), process_time()
            cpu.emu_start(0xc02ce8f0, 0x580000, timeout=30_000_000)
            elapsed, cpu_seconds = perf_counter() - wall, process_time() - thread
            state = bytes(cpu.mem_read(obj + 0x28, 20))
            byte_count, stored_count = struct.unpack_from('<Q', state)[0], struct.unpack_from('<I', state, 16)[0]
            status, pc = cpu.reg_read(UC_ARM_REG_R0), cpu.reg_read(UC_ARM_REG_PC)
            if pc != 0x580000 or status != 0 or stored_count != count or byte_count != count * cluster_bytes:
                raise ValueError(f'unexpected extent state: pc={pc:x} status={status} '
                                 f'clusters={stored_count}/{count} bytes={byte_count}')
            results.append({'repeat': repeat, 'cluster_bytes': cluster_bytes, 'clusters': count,
                            'extent_bytes': byte_count, 'fat_sha256': sha256(table).hexdigest(),
                            'status': status, 'wall_s': elapsed, 'cpu_s': cpu_seconds})
    return {'scope': 'isolated stock exfat ARM extent with RAM lookup and no-op locks, not WinCE or real MMC',
            'logical_file_bytes': size, 'samples': results}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('firmware_root', type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.firmware_root), indent=2))
