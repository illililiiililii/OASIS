import ctypes
import os
import struct
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from gd13my_block_clock import install_block_clock
from gd13my_mmio import DebugUart
from unicorn import UC_ARCH_ARM, UC_MODE_ARM, Uc
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R3


class NativeUartTests(unittest.TestCase):
    def execute(self, native):
        cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        clock = install_block_clock(cpu, lambda *_: None)
        if clock is None or not hasattr(clock.library, 'gd13my_uart3_read'):
            self.skipTest('requires experimental native clock DLL')
        clock.service_at = (1 << 64) - 1
        cpu.mem_map(0x1000, 0x1000)
        # read register, store result, decrement, branch
        cpu.mem_write(0x1000, struct.pack('<4I', 0xe5902044, 0xe4812004, 0xe2533001, 0x1afffffb))
        uart = DebugUart()
        reads = Counter()
        writes = []

        def read(_cpu, offset, width, _target):
            reads[offset] += 1
            return uart.read(offset, width)

        def write(_cpu, offset, width, value, _target):
            writes.append((offset, width, value))
            uart.write(offset, width, value)

        if native:
            state = clock.map_uart3_experiment(cpu, 0x49020000, 4096, read, write, None, uart)
        else:
            state = None
            cpu.mmio_map(0x49020000, 4096, lambda c, o, w, d: read(c, o, w, d),
                         None, lambda c, o, w, v, d: write(c, o, w, v, d), None)
        cpu.reg_write(UC_ARM_REG_R0, 0x49020000)
        cpu.reg_write(UC_ARM_REG_R1, 0x1200)
        for value in (0x12345678, 0x89abcdef, 0):
            uart.write(0x44, 4, value)
            cpu.reg_write(UC_ARM_REG_R3, 16)
            cpu.emu_start(0x1000, 0x1010, count=128)
        if state:
            reads[0x44] += state.reads
        return bytes(cpu.mem_read(0x1200, 192)), dict(reads), writes, clock.units

    def test_real_arm_values_counts_and_clock_match(self):
        baseline = self.execute(False)
        optimized = self.execute(True)
        self.assertEqual(baseline, optimized)
        self.assertEqual(baseline[1], {0x44: 48})

    def test_widths_fallback_and_reset(self):
        cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        clock = install_block_clock(cpu, lambda *_: None)
        if clock is None or not hasattr(clock.library, 'gd13my_uart3_read'):
            self.skipTest('requires experimental native clock DLL')
        uart, fallback = DebugUart(), []
        def read(_cpu, offset, width, _target):
            fallback.append((offset, width))
            return uart.read(offset, width)
        state = clock.map_uart3_experiment(cpu, 0x49020000, 4096, read,
                                           lambda _c, o, w, v, _t: uart.write(o, w, v), None, uart)
        fn = clock.library.gd13my_uart3_read
        fn.restype = ctypes.c_uint64
        fn.argtypes = (ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint, ctypes.c_void_p)
        for value in (0x12345678, 0xfedcba98):
            uart.write(0x44, 4, value)
            for width in (1, 2, 4):
                self.assertEqual(fn(None, 0x44, width, ctypes.byref(state)), uart.read(0x44, width))
        uart.write(0x54, 4, 2)
        self.assertEqual(fn(None, 0x44, 4, ctypes.byref(state)), uart.read(0x44, 4))
        self.assertEqual(fn(None, 0x14, 4, ctypes.byref(state)), 0x60)
        self.assertEqual(fallback, [(0x14, 4)])
        self.assertEqual(state.reads, 7)


if __name__ == '__main__':
    unittest.main()
