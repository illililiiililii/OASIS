"""Read-only routing experiment for the pinned GD Gen4 JNI (no Android or audio device)."""
from hashlib import sha256
from pathlib import Path
from sys import argv
from struct import unpack

from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1

EXPECTED = '4fe9e99f9f343776ce6f8bc7335d40f6da1ae4c8827a2a14c5b28d5eb2d8ff3e'


def trial(library):
    if sha256(library.read_bytes()).hexdigest() != EXPECTED:
        raise ValueError('Unexpected Gen4 JNI')
    cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    cpu.mem_map(0, 0x400000)
    with library.open('rb') as handle:
        elf = ELFFile(handle)
        for section in ('.rel.dyn', '.rel.plt'):
            for relocation in elf.get_section_by_name(section).iter_relocations():
                if any(addr <= relocation['r_offset'] < addr + 12 for addr in (0x190bb0, 0x14a1bc)):
                    raise ValueError('Relocated table')
        for segment in elf.iter_segments():
            if segment['p_type'] == 'PT_LOAD':
                cpu.mem_write(segment['p_vaddr'], segment.data())

    def call(address, arg, stream=0):
        cpu.reg_write(UC_ARM_REG_LR, 0x300001)
        cpu.reg_write(UC_ARM_REG_R0, arg)
        cpu.reg_write(UC_ARM_REG_R1, stream)
        cpu.emu_start(address | 1, 0x300000, count=32)
        if cpu.reg_read(UC_ARM_REG_PC) != 0x300000:
            raise RuntimeError('Leaf function did not return')
        return cpu.reg_read(UC_ARM_REG_R0)

    def lookup():
        return [call(0x9c6f8, 0, index) for index in range(4)]

    print('unrelocated initial table + fallback', lookup())
    for label, setter, value in [('music', 0x9c734, 3), ('guidance', 0x9c728, 13),
                                 ('system', 0x9c740, 1), ('alternate guidance', 0x9c728, 10)]:
        call(setter, value)
        writable = unpack('<3I', cpu.mem_read(0x190bb0, 12))
        print(label, writable, lookup())
        if lookup() != [3, 5, 1, 3] or writable[{0x9c728: 0, 0x9c734: 1, 0x9c740: 2}[setter]] != value:
            raise ValueError('Unexpected stream lookup')


if __name__ == '__main__':
    trial(Path(argv[1]))
