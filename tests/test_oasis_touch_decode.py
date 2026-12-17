"""Compare the trace decoder against the actual pinned ARM driver instructions."""
from hashlib import sha256
from pathlib import Path
import struct
import unittest

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8

from gd13my_mmio import TouchController
from inspect_ce import inspect_rom
from oasis_touch_decode import decode_driver_reply

ROM = Path('D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel')
ROM_HASH = '272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'


class TouchDriverDecode(unittest.TestCase):
    @unittest.skipUnless(ROM.is_file(), 'Pinned stock ROM not available')
    def test_synthetic_samples_match_arm_register_writes(self):
        image = ROM.read_bytes()
        self.assertEqual(sha256(image).hexdigest(), ROM_HASH)
        _, read = inspect_rom(image, include_reader=True)
        code, _ = read(0x84caa000, 10257)
        self.assertEqual(code[0x36c:0x370], bytes.fromhex('20e4a0e1'))
        cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        cpu.mem_map(0xc0841000, 0x1000)
        cpu.mem_write(0xc084136c, code[0x36c:0x3ac])
        cpu.mem_map(0x200000, 0x1000)
        cpu.reg_write(UC_ARM_REG_R6, 0x200000)
        cpu.reg_write(UC_ARM_REG_R8, 0x200004)
        cpu.reg_write(UC_ARM_REG_R7, 0x200008)
        touch = TouchController()
        values = [0, 0xc200ffff, 0xffffffff]
        for x, y in ((0, 0), (400, 240), (160, 96), (640, 384), (799, 479), (1023, 1023)):
            for down in (False, True):
                touch.submit(x, y, down)
                values.append(touch.pending)
        for raw in values:
            with self.subTest(raw=hex(raw)):
                cpu.reg_write(UC_ARM_REG_R0, raw)
                cpu.emu_start(0xc084136c, 0xc08413ac)
                actual = struct.unpack('<III', cpu.mem_read(0x200000, 12))
                self.assertEqual(decode_driver_reply(raw), actual)


if __name__ == '__main__':
    unittest.main()
