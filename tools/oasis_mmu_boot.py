"""Replay .061 ARM mailbox setup, IVA TLB writes and unanswered boot in Unicorn."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2)

SHA = "4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae"
BASE = 0x10000000
ARM = BASE + 0x250000
STACK = 0x20008000
MMU, MAIL, PRM, CM, CTRL = range(0x30000000, 0x30005000, 4096)
QUEUE, IMAGE = 0x40000000, 0x50000000


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def replay(image, queue_pa, exchange=None):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    for addr, length in [(BASE, len(image)), (STACK - 0x8000, 0x10000),
                         (MMU, 0x5000), (QUEUE, 0x20000), (IMAGE, 4096)]:
        cpu.mem_map(addr, (length + 4095) & ~4095)
    cpu.mem_write(BASE, image)

    def put(address, value):
        cpu.mem_write(address, struct.pack('<I', value))

    def word(address):
        return struct.unpack('<I', cpu.mem_read(address, 4))[0]

    for offset, va in [(0xa170, CM), (0xa174, PRM), (0xa178, MAIL),
                       (0xa17c, CTRL), (0xa184, MMU)]:
        put(ARM + offset, va)
    for addr in (MMU, MAIL):
        put(addr + 0x14, 1)  # reset done
    put(PRM + 0x58, 0x100)
    registers = {MMU: [], MAIL: [], CTRL: [], IMAGE: []}
    polls = []

    def capture(machine, access, address, size, value, base):
        check(size == 4, address)
        registers[base].append((address - base, value))

    def intercept(machine, address, size, unused):
        r0, r1, r2 = map(cpu.reg_read, (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2))
        offset = address - ARM
        result = 0
        if offset == 0x8c60:
            check((r0, r1, r2) == (0x20000, 4, 0xffff), 'queue allocation')
            put(word(cpu.reg_read(UC_ARM_REG_SP)), queue_pa)
            result = QUEUE
        elif offset == 0x8a40:
            check((r0, r1, r2) == (0x83c00000, 0, 0x400000), 'image map')
            result = IMAGE
        elif offset == 0x8fa4:
            check((r0, r1, r2) == (ARM + 0xa298, 0, 48), 'descriptor clear')
            cpu.mem_write(r0, bytes(r2))
            result = r0
        elif offset == 0x8a50:
            if exchange and r0 == 10000 and 10000 not in polls:
                reply = exchange(word(IMAGE + 0x800))
                put(IMAGE + 0x804, reply)
            polls.append(r0)
        elif offset not in (0x8b40, 0x82a8, 0x7b78):
            return
        cpu.reg_write(UC_ARM_REG_R0, result)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    for addr in registers:
        cpu.hook_add(UC_HOOK_MEM_WRITE, capture, addr, begin=addr, end=addr + 4095)
    cpu.hook_add(UC_HOOK_CODE, intercept)

    def run(offset, stop=STACK + 256):
        cpu.reg_write(UC_ARM_REG_LR, STACK + 256)
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        cpu.emu_start(ARM + offset, stop, count=15000)
        check(cpu.reg_read(UC_ARM_REG_PC) == stop, hex(offset))
        return cpu.reg_read(UC_ARM_REG_R0)

    check(run(0x6424) == 1, 'allocation')
    run(0x7730, ARM + 0x77dc)  # end after mailbox setup
    run(0x7470)
    run(0x7200)
    result = run(0x75e8)
    if not exchange:
        check(result == 0, 'no DSP present')
    check(registers[CTRL] == [(0x404, 0), (0x400, 0x83c00000)], registers[CTRL])
    check(registers[MAIL] == [(16, 2), (0x104, 0), (0x100, 12),
                              (0x104, 4), (0x40, queue_pa)], registers[MAIL])
    check(registers[IMAGE] == [(0x800, 0), (0x804, 0), (0x800, 0xabcd5678)],
          registers[IMAGE])
    check(polls.count(10000) == (1 if result else 101), polls)
    # OMAP3530 DSPLink omap3530_hal_mmu.c sizeMask values.
    pages = []
    expected = [(16, 2)]
    for slot, (base, mask, flags) in enumerate(
            [(0x48094000, 2, 0x40), (queue_pa, 1, 0x1c0)] +
            [(0x83c00000 + n * 0x100000, 0, 0x40) for n in range(4)]):
        expected.extend([(0x58, base | 12 | mask), (0x5c, base | flags),
                         (0x50, slot << 4), (0x54, 1)])
        pages.append(dict(slot=slot, va=hex(base), pa=hex(base),
                          bytes=(1048576, 65536, 4096)[mask]))
    expected.extend([(0x50, 0x1860), (0x44, 2)])
    check(registers[MMU] == expected, registers[MMU])
    check(word(QUEUE) == 0x3000 and word(ARM + 0xa2f4) == 0x20000, "queue sizes")
    check(word(QUEUE + 0x3c) == 0x48094000, "DSP mailbox address")
    return dict(arm_result=result, queue_header_hex=bytes(cpu.mem_read(QUEUE, 0xa0)).hex(),
                synthetic_queue_pa=hex(queue_pa), initial_identity_pages=pages,
                queue_descriptor_bytes=word(QUEUE), queue_allocated_bytes=word(ARM + 0xa2f4),
                polls_without_reply=polls.count(10000),
                writes={name: [[hex(off), hex(val)] for off, val in registers[addr]]
                        for name, addr in [('mailbox', MAIL), ('control', CTRL),
                                           ('mmu', MMU), ('image', IMAGE)]})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bridge', required=True, type=Path)
    raw = parser.parse_args().bridge.read_bytes()
    check(hashlib.sha256(raw).hexdigest() == SHA, 'wrong bridge hash')
    mapped = pefile.PE(data=raw).get_memory_mapped_image()
    print(json.dumps(dict(sha256=SHA, scope='ARM only, synthetic MMIO and allocators',
                          cases=[replay(mapped, pa) for pa in (0x60100000, 0x60210000)]),
                     indent=2))

