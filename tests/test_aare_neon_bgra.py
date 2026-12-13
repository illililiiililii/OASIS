"""Compare the isolated Cortex-A8 converter with h264bsd's actual C path."""

import os
from pathlib import Path
import random
import subprocess
from tempfile import TemporaryDirectory
import unittest

from elftools.elf.elffile import ELFFile
from unicorn import UC_ARCH_ARM, UC_HOOK_BLOCK, UC_MODE_ARM, Uc
from unicorn.arm_const import (
    UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1,
    UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP, UC_CPU_ARM_CORTEX_A8,
)

ROOT = Path(__file__).resolve().parents[1]
LOCAL = Path(os.environ.get('LOCALAPPDATA', ''))
GCC = LOCAL / 'i30-phase5-tools/arm-gnu-14.2/bin/arm-none-eabi-gcc.exe'
DECODER = LOCAL / 'i30-gd13my/aare-build/h264bsd/src/h264bsd_decoder.c'


@unittest.skipUnless(GCC.is_file() and DECODER.is_file(), 'local ARM GCC and h264bsd required')
class AareNeonBgraTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as temporary:
            output = Path(temporary) / 'convert.elf'
            common = [str(GCC), '-marm', '-O2', '-ffunction-sections', '-fdata-sections']
            scalar = output.with_name('scalar.o')
            neon = output.with_name('neon.o')
            blocks = output.with_name('blocks.o')
            subprocess.run([*common, '-march=armv4t', '-Os', '-x', 'c', '-c',
                            str(ROOT / 'src/ce/ce_aa_bgra.h'), '-o', str(blocks)], check=True)
            flat = output.with_name('flat.o')
            subprocess.run([*common, '-march=armv4t', '-Os', '-x', 'c', '-c', '-DI30_BGRA_FLAT_TRIAL',
                            '-Di30_bgra_blocks=i30_flat_blocks', str(ROOT / 'src/ce/ce_aa_bgra.h'),
                            '-o', str(flat)], check=True)
            subprocess.run([*common, '-march=armv4t', '-c', str(DECODER), '-o', str(scalar)], check=True)
            subprocess.run([*common, '-mcpu=cortex-a8', '-mfpu=neon', '-mfloat-abi=softfp', '-O3',
                            '-c', str(ROOT / 'src/ce/ce_aa_bgra_neon.c'), '-o', str(neon)], check=True)
            subprocess.run([*common, '-nostdlib', '-Wl,--gc-sections,-Ttext=0x10000,-e,h264bsdConvertToBGRA',
                            '-Wl,-u,i30_yuv420_bgra_neon', str(scalar), str(neon),
                            '-Wl,-u,i30_bgra_blocks,-u,i30_flat_blocks', str(blocks), str(flat), '-o', str(output)], check=True)
            with output.open('rb') as stream:
                elf = ELFFile(stream)
                cls.parts = [(section['sh_addr'], section.data()) for section in elf.iter_sections()
                             if section['sh_flags'] & 2 and section['sh_type'] == 'SHT_PROGBITS']
                cls.symbols = {symbol.name: symbol['st_value']
                               for symbol in elf.get_section_by_name('.symtab').iter_symbols()}

    def convert(self, width, height, data, name):
        machine = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        machine.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
        machine.mem_map(0x10000, 0x20000)
        for address, code in self.parts:
            machine.mem_write(address, code)
        machine.mem_map(0x100000, 0x400000)
        machine.mem_write(0x100000, data)
        end = 0x200000 + width * height * 4
        machine.mem_write(end, b'guard')
        for register, value in ((UC_ARM_REG_C1_C0_2, 0x00f00000), (UC_ARM_REG_FPEXC, 1 << 30),
                                (UC_ARM_REG_R0, width), (UC_ARM_REG_R1, height), (UC_ARM_REG_R2, 0x100000),
                                (UC_ARM_REG_R3, 0x200000), (UC_ARM_REG_SP, 0x4ff000),
                                (UC_ARM_REG_LR, 0x20000)):
            machine.reg_write(register, value)
        instructions = 0

        def count(_machine, _address, size, _user):
            nonlocal instructions
            instructions += size // 4

        machine.hook_add(UC_HOOK_BLOCK, count)
        machine.emu_start(self.symbols[name], 0x20000, timeout=8_000_000)
        self.assertEqual(machine.reg_read(UC_ARM_REG_PC), 0x20000)
        self.assertEqual(machine.mem_read(end, 5), b'guard')
        return machine.mem_read(0x200000, end - 0x200000), instructions

    def test_block_clipping_and_shared_chroma(self):
        for u, v in ((0, 0), (0, 255), (255, 0), (255, 255), (128, 128)):
            data = bytes(range(256)) + bytes([u]) * 64 + bytes([v]) * 64
            scalar, _ = self.convert(16, 16, data, 'h264bsdConvertToBGRA')
            blocks, _ = self.convert(16, 16, data, 'i30_bgra_blocks')
            self.assertEqual(blocks, scalar)

    def test_flat_cells(self):
        w, h = 800, 480
        rand = random.Random(0xAA)
        for kind in ('flat', 'stripes', 'noise'):
            y = {'flat': bytes([80]) * (w*h),
                 'stripes': bytes((x // 23 + row // 13) % 256 for row in range(h) for x in range(w)),
                 'noise': rand.randbytes(w*h)}[kind]
            data = y + rand.randbytes(w*h//2)
            reference, old = self.convert(w, h, data, 'i30_bgra_blocks')
            result, new = self.convert(w, h, data, 'i30_flat_blocks')
            self.assertEqual(result, reference)
            if kind != 'noise':
                self.assertLess(new, old)
            print(kind, old, new)

    def test_matches_h264bsd_bgra_on_full_frames(self):
        randomizer = random.Random(0xA8)
        for width, height in ((8, 2), (24, 6), (320, 240), (800, 480)):
            with self.subTest(width=width, height=height):
                data = randomizer.randbytes(width * height * 3 // 2)
                scalar, scalar_count = self.convert(width, height, data, 'h264bsdConvertToBGRA')
                neon, neon_count = self.convert(width, height, data, 'i30_yuv420_bgra_neon')
                blocks, block_count = self.convert(width, height, data, 'i30_bgra_blocks')
                self.assertEqual(blocks, scalar)
                self.assertLess(block_count, scalar_count)
                self.assertEqual(neon, scalar)
                self.assertEqual(neon[3::4], bytearray([255]) * (width * height))
                self.assertLess(neon_count, scalar_count)


if __name__ == '__main__':
    unittest.main()
