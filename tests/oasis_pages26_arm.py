"""Compile the offline VIDEO guard for ARM and exercise it without a guest."""
import os
from pathlib import Path
import struct
import subprocess
import tempfile

from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC


def compile_probe(src, *, flags=(), language="c"):
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp) / 'pages.elf'
        subprocess.run([os.environ['GD13MY_HOME_CC'], '-Os', '-Wall', '-Werror',
                        '-mcpu=cortex-a8', '-marm', '-mfloat-abi=soft', '-ffreestanding',
                        '-nostdlib', '-Wl,-Ttext=0x10000,-e,probe',
                        '-I', str(Path(__file__).resolve().parents[1]/'src/ce/experiments'),
                        *flags, '-x', language, '-', '-o', str(image)], input=src.encode(), check=True)
        cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        cpu.mem_map(0x10000, 0x20000)
        with image.open('rb') as f:
            elf = ELFFile(f)
            pc = elf.header.e_entry
            for section in elf.iter_sections():
                if section['sh_flags'] & 2 and section['sh_type'] != 'SHT_NOBITS':
                    cpu.mem_write(section['sh_addr'], section.data())

    return cpu, pc


def run():
    src = '#include "ce_dsp_pages.h"\nint probe(const I30DspPages *a, unsigned n, const I30DspPages *b, unsigned s){return i30_dsp_video_pair(a,n,b,s);}'
    cpu, pc = compile_probe(src)

    def check(expected, *, va=0x32000000, pa=0x8364b000, pages=188, shift=8,
              locked=1, hole=None, n=2517, count=None):
        def write(addr, *words):
            cpu.mem_write(addr, struct.pack('<%dI' % len(words), *words))
        write(0x20000, 0x31000000, 0x83600000, 4096, 1, 0x21000, 1)
        write(0x21000, 0x83600000 >> shift)
        write(0x20040, va, pa, pages * 4096, pages if count is None else count,
              0x22000, locked)
        write(0x22000, *[((pa + i*4096) >> shift) ^ int(i == hole) for i in range(pages)])
        for i, arg in enumerate((0x20000, n, 0x20040, shift)):
            cpu.reg_write(UC_ARM_REG_R0 + i, arg)
        cpu.reg_write(UC_ARM_REG_SP, 0x2fff0)
        cpu.reg_write(UC_ARM_REG_LR, 0x2fff8)
        cpu.emu_start(pc, 0x2fff8, count=20000)
        if cpu.reg_read(UC_ARM_REG_R0) != expected or cpu.reg_read(UC_ARM_REG_PC) != 0x2fff8:
            raise AssertionError((expected, va, pa, pages, shift, locked, hole, n, count))

    for shift in (0, 8, 12):
        check(1, shift=shift)
    check(1, pa=0x83c00000 - 188*4096)
    for i in range(188):
        check(0, hole=i)
    for case in (dict(locked=0), dict(pa=0), dict(pa=0x83600000), dict(va=0x31000000),
                 dict(pa=0x84177000), dict(pa=0x8364b001), dict(pages=187),
                 dict(count=187), dict(va=0xfffff000), dict(n=0), dict(n=4097),
                 dict(shift=13), dict(pa=0x83c00000 - 187*4096)):
        check(0, **case)
    print("ARM VIDEO preflight: 4 valid, 188 individual PFN errors, 13 invalid descriptors passed")


if __name__ == '__main__':
    run()
