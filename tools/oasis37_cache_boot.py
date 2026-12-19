"""OASIS .061 cache policy at first command wait. No decode or device access."""
import argparse
import hashlib
import struct
from pathlib import Path
from types import SimpleNamespace

import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM

import oasis_mmu_boot as boot
from oasis_stock_core import execute, image, BASE, SIZE


def check(bridge, lib, pa):
    snapshots = []
    args = SimpleNamespace(bridge=bridge, lib=lib, model=True, follow=True,
                           ownership=True, pa=pa, licfg_reset=True, inspect_boot=snapshots.append)
    arm = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    arm.mem_map(BASE, SIZE)
    arm.mem_map(pa, 65536)
    arm.mem_write(BASE, bytes(image(bridge)))
    report = boot.replay(pefile.PE(data=bridge.read_bytes()).get_memory_mapped_image(), pa)
    arm.mem_write(BASE + 0x800, struct.pack('<I', int(report['writes']['image'][-1][1], 16)))
    arm.mem_write(pa, bytes.fromhex(report['queue_header_hex']))
    runner = execute(args, arm)
    try:
        next(runner)
        regs, = snapshots
    finally:
        runner.close()
    # One MAR per 16 MiB. No implicit defaults for missing firmware writes.
    mars = tuple(regs[0x01848000 + i*4] for i in range(0x80, 0x84))
    policy = (regs[0x01840000], regs[0x01840040], regs[0x01c20040], *mars)
    print(hex(pa), 'L2CFG L1DCFG LICFG0 MAR80..83', *map(hex, policy),
          'last L2IBAR', hex(regs[0x01844018]))
    if policy != (2, 7, 0xf0, 1, 1, 1, 1) or regs[0x01844018] != pa:
        raise ValueError('boot cache policy changed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bridge', type=Path)
    parser.add_argument('lib', type=Path)
    opts = parser.parse_args()
    if hashlib.sha256(opts.lib.read_bytes()).hexdigest() != (
            '8ebd51c93f7fb70f794f7d65c1791ba523a9e03b636ac6730a299bbd58de3a5c'):
        raise ValueError('unexpected core')
    for address in (0x80100000, 0x81100000, 0x82100000):
        check(opts.bridge, opts.lib.resolve(), address)
