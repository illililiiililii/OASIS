"""Read-only .061 XIP and video pool checks. Only local ARM code fragments run."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack

import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_PC, UC_ARM_REG_LR

from extract_spd import read_members
from inspect_ce import inspect_rom
from phase1_rom import expand, module_details


def run(cpu, start, stop, *args):
    for i, arg in enumerate(args):
        cpu.reg_write(UC_ARM_REG_R0 + i, arg)
    cpu.reg_write(UC_ARM_REG_SP, 0x2000f000)
    cpu.reg_write(UC_ARM_REG_LR, stop)
    cpu.emu_start(start, stop, count=300)
    assert cpu.reg_read(UC_ARM_REG_PC) == stop


def audit(directory):
    if not __debug__:
        raise ValueError('Enable assertions')
    streams = read_members((directory / 'BSP.hdr').read_bytes(), (directory / 'BSP.spd.000').read_bytes())
    image, = (raw for _, _, raw, entry, _ in streams if entry['name'] == 'kernel')
    assert sha256(image).hexdigest() == '272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
    rom, read = inspect_rom(image, include_reader=True)
    rows = {r['name'].lower(): r for r in rom['contents']}
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    obj, request, stop = 0x20000000, 0x20001000, 0x20002000
    cpu.mem_map(obj, 0x10000)

    def load(base, data):
        cpu.mem_map(base, (len(data) + 4095) & ~4095)
        cpu.mem_write(base, data)

    def words(addr, count):
        return unpack('<' + str(count) + 'I', cpu.mem_read(addr, count * 4))

    for name in ('nk.exe', 'ddi.dll', 'camera.dll'):
        section = module_details(rows[name], read)['sections'][0]
        load(int(section['runtime_va'], 16), read(int(section['stored_va'], 16), section['stored_bytes'])[0])
    run(cpu, 0x8400ab70, 0x8400ab74)
    table = cpu.reg_read(UC_ARM_REG_R0)
    assert table == 0x8400ab7c and words(table + 13 * 12, 3) == (0, 0, 0)
    print('OEM map VA, PA, MiB')
    for offset in range(0, 13 * 12, 12):
        print('%08x %08x %d' % words(table + offset, 3))
    va, pa, mib = words(table, 3)
    assert (va, pa, mib) == (0x84000000, 0x80000000, 256)
    assert words(0x84008088, 3) == (0x1012008, 0, 0x84019638)
    run(cpu, 0x84019670, 0x84019678)
    assert cpu.reg_read(UC_ARM_REG_R0) == 0x4830a204  # Stop before mapping.
    run(cpu, 0x8400cc1c, 0x8400cc34, obj, obj + 4)
    extra, length = words(obj, 2)
    print('CE RAM PA %08x..%08x and %08x..%08x (end exclusive)' %
          (int(rom['ram_start'], 16) - va + pa, int(rom['ram_end'], 16) - va + pa,
           extra - va + pa, extra + length - va + pa))
    run(cpu, 0xc08f1014, stop, obj, obj + 4)
    size, display = words(obj, 2)
    assert (size, display) == (0x800000, 0x84000000)
    assert display + size == extra - va + pa

    # Substitute inert RAM for DISPC. No physical address is dereferenced.
    run(cpu, 0xc0881ecc, 0xc0881edc)
    assert cpu.reg_read(UC_ARM_REG_R0) == 0x48050400
    assert cpu.reg_read(UC_ARM_REG_R0 + 2) == 0x400
    run(cpu, 0xc0882898, 0xc088289c)
    assert cpu.reg_read(UC_ARM_REG_R0 + 7) == 0xc0885110
    cpu.reg_write(UC_ARM_REG_R0 + 7, obj)
    cpu.reg_write(UC_ARM_REG_R0 + 4, obj)
    cpu.mem_write(obj + 0x3c, pack('<I', request))
    cpu.mem_write(obj + 0x94, pack('<I', 480))
    cpu.mem_write(obj + 0x70, pack('<I', 1600))
    cpu.mem_write(request + 0xbc, pack('<I', 0xdeadbeef))
    for marker in (0, 0x30000000, 0x31000000):
        cpu.mem_write(request + 0x14c, pack('<I', marker))
        cpu.mem_write(obj + 0xa4, pack('<I', 0x12345678))
        run(cpu, 0xc088298c, 0xc088299c)
        assert words(obj + 0xa4, 1) == (marker,)
        if marker:
            run(cpu, 0xc08847e8, 0xc0884890)
            assert words(obj + 0xc4, 12)[::3] == tuple(marker + i * 480 * 1600 for i in range(4))
    print('Camera VID2 BA0 and 4 synthetic surface bases matched')

    row = rows['videodev.dll']
    data = read(row['stored_va'], row['packed'])[0]
    if row['packed'] != row['unpacked']:
        data = expand(data, row['unpacked'])
    assert sha256(data).hexdigest() == '8ea6bc31284d8225680ff0dad537e037df2126f7bdf05de490739c7771787ebf'
    load(0x10000000, pefile.PE(data=data).get_memory_mapped_image())
    run(cpu, 0x1000acc8, 0x1000ace8)
    upper, span = (cpu.reg_read(UC_ARM_REG_R0 + i) for i in (1, 2))
    assert (upper, span) == (0x83600000, 0x600000)
    run(cpu, 0x1000ad9c, 0x1000ada8)
    lower = cpu.reg_read(UC_ARM_REG_R0 + 1)
    assert lower == int(rom['ram_end'], 16) - va + pa == 0x82800000
    assert cpu.reg_read(UC_ARM_REG_R0 + 2) == upper
    print('pool boundaries %08x %08x %08x %08x %08x' %
          (lower, upper, upper + span, display, display + size))

    def skip_log(c, address, size, user):
        c.reg_write(UC_ARM_REG_PC, c.reg_read(UC_ARM_REG_LR))

    cpu.hook_add(UC_HOOK_CODE, skip_log, begin=0x1000e084, end=0x1000e084)
    for width, height in [(320, 240), (352, 288), (640, 360), (640, 368), (720, 480),
                          (800, 480), (800, 481), (816, 480)]:
        # Last two synthetic dimension pairs test the branch only. No bitstream.
        cpu.mem_write(obj, bytes(0x700))
        cpu.mem_write(request, pack('<8I', 6, 0, width, height, 0, 320, 240, 640))
        cpu.mem_write(request + 0x74, pack('<I', 3))
        run(cpu, 0x1000858c, stop, obj, request, 1)
        param = 5 if width * height <= 384000 else 3
        assert words(obj + 0x18, 13) == (0xb00, 6, 2, 3, *([width, height] * 3), 1, param, 1)
        # Stop before copying memory response data or running allocation code.
        run(cpu, 0x100094a4, 0x100096d4, obj, request, 1)
        assert words(obj + 0x158, 4) == (0xb01, 6, 2, 3)
        assert words(obj + 0x16c, 8) == (*([width, height] * 3), 1, param)
        assert words(obj + 0x254, 1) == (1,)
        print(f'{width}x{height} query +44 and init +188 = {param}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='Original GD13MY directory containing BSP.hdr')
    audit(parser.parse_args().directory)
