"""Bound stock timer-block extraction to the pinned ROM."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from oasis_timer_block_evidence import extract

ROM = Path('D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel')


class TimerBlockEvidence(unittest.TestCase):
    def test_reject_unpinned_rom(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'other.bin'
            path.write_bytes(b'not a stock ROM')
            with self.assertRaisesRegex(ValueError, 'unexpected stock ROM'):
                extract(path)

    @unittest.skipUnless(ROM.is_file(), 'Pinned stock ROM not available')
    def test_pinned_block_has_timer_counter_load(self):
        data = extract(ROM)
        instruction = next(row for row in data['instructions'] if row['address'] == '0x8400c35c')
        self.assertEqual(instruction['bytes'], '287093e5')
        self.assertEqual(instruction['operands'], 'r7, [r3, #0x28]')
        wrapper = next(row for row in data['indirect_wrapper'] if row['address'] == '0x84022ec4')
        self.assertEqual((wrapper['mnemonic'], wrapper['operands']), ('bx', 'r3'))
        caller = next(row for row in data['possible_static_caller'] if row['address'] == '0x8401ff40')
        self.assertEqual((caller['mnemonic'], caller['operands']), ('bl', '#0x84022eb0'))

    @unittest.skipUnless(ROM.is_file(), 'Pinned stock ROM not available')
    def test_pinned_irq_switch_preserves_fiq_mask(self):
        from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
        from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR

        data = extract(ROM)
        code = bytes.fromhex(''.join(i['bytes'] for i in data['irq_switch']))
        cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        cpu.mem_map(0x84022000, 0x1000)
        cpu.mem_write(0x84022998, code)
        for initial in (0x13, 0x53, 0x93, 0xd3):
            for address, expected_irq in ((0x84022998, 0), (0x840229a8, 0x80)):
                with self.subTest(initial=initial, entry=address):
                    cpu.reg_write(UC_ARM_REG_CPSR, initial)
                    cpu.reg_write(UC_ARM_REG_LR, 0x84022a00)
                    cpu.emu_start(address, 0x84022a00, count=4)
                    self.assertEqual(cpu.reg_read(UC_ARM_REG_CPSR) & 0xdf,
                                     (initial & ~0x80) | expected_irq)


if __name__ == '__main__':
    unittest.main()
