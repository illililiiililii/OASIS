import ctypes
import os
import struct
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from gd13my_block_clock import install_block_clock
from gd13my_mmio import DebugUart, GpTimer, OmapIntc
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

    def test_arm_loop_keeps_timer_irq_poll_and_ack_order(self):
        def run(native):
            cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
            events = []
            def service(_cpu, address, size, _data):
                pending = intc.pending()
                events.append((clock.units, address, size, tuple(pending)))
                if pending:
                    timer.write(0x18, 4, 1)
                    timer.write(0x38, 4, timer.counter() + 3)
                clock.service_at = clock.units + 40
            clock = install_block_clock(cpu, service)
            if clock is None or not hasattr(clock.library, 'gd13my_uart3_read'):
                self.skipTest('requires experimental native clock DLL')
            clock.service_at = 40
            timer = GpTimer(lambda: clock.units // 100)
            intc = OmapIntc({37: timer})
            intc.write(0xa8, 4, 1 << 5)
            timer.write(0x1c, 4, 1)
            timer.write(0x24, 4, 0x41)
            timer.write(0x38, 4, 3)
            cpu.mem_map(0x1000, 0x1000)
            cpu.mem_write(0x1000, struct.pack('<3I', 0xe5902044, 0xe2533001, 0x1afffffc))
            uart = DebugUart()
            read = lambda _c, o, w, _t: uart.read(o, w)
            write = lambda _c, o, w, v, _t: uart.write(o, w, v)
            if native:
                clock.map_uart3_experiment(cpu, 0x49020000, 4096, read, write, None, uart)
            else:
                cpu.mmio_map(0x49020000, 4096, read, None, write, None)
            cpu.reg_write(UC_ARM_REG_R0, 0x49020000)
            cpu.reg_write(UC_ARM_REG_R3, 5000)
            cpu.emu_start(0x1000, 0x100c, count=20000)
            return events, clock.units, timer.read(0x18, 4), cpu.reg_read(UC_ARM_REG_R3)
        baseline, native = run(False), run(True)
        self.assertEqual(baseline, native)
        self.assertTrue(any(event[3] == (37,) for event in baseline[0]))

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

    def test_interleaved_partial_writes_reset_modes_and_fallback(self):
        cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        clock = install_block_clock(cpu, lambda *_: None)
        if clock is None or not hasattr(clock.library, 'gd13my_uart3_read'):
            self.skipTest('requires experimental native clock DLL')
        native, baseline = DebugUart(), DebugUart()
        fallback = Counter()
        def read(_cpu, offset, width, _target):
            fallback[offset] += 1
            return native.read(offset, width)
        state = clock.map_uart3_experiment(cpu, 0x49020000, 4096, read,
                                           lambda _c, o, w, v, _t: native.write(o, w, v), None, native)
        fn = clock.library.gd13my_uart3_read
        fn.restype = ctypes.c_uint64
        fn.argtypes = (ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint, ctypes.c_void_p)
        expected = Counter()
        operations = (
            ('w', 0x44, 4, 0x12345678), ('r', 0x44, 4, 0),
            ('w', 0x44, 1, 0xa5), ('r', 0x44, 1, 0), ('r', 0x44, 2, 0),
            ('w', 0x44, 2, 0xbeef), ('r', 0x44, 4, 0),
            ('w', 0x0c, 1, 0x80), ('w', 0, 1, 0x31), ('r', 0, 1, 0),
            ('w', 0x0c, 1, 0xbf), ('r', 8, 1, 0), ('w', 0x0c, 1, 0),
            ('w', 0, 1, 0x41), ('r', 0, 1, 0), ('r', 0x14, 4, 0),
            ('r', 0x44, 3, 0), ('w', 0x54, 4, 2), ('r', 0x44, 4, 0),
            ('w', 0x54, 1, 2), ('w', 0x44, 4, 0xcafebabe), ('r', 0x44, 4, 0),
            ('w', 0x54, 2, 2), ('r', 0x44, 2, 0),
        )
        for op, offset, width, value in operations:
            if op == 'w':
                native.write(offset, width, value)
                baseline.write(offset, width, value)
            else:
                expected[offset] += 1
                self.assertEqual(fn(None, offset, width, ctypes.byref(state)), baseline.read(offset, width))
            self.assertEqual(native.data, baseline.data)
            self.assertEqual(native.output, baseline.output)
            self.assertEqual(native.divisor_low, baseline.divisor_low)
        fallback[0x44] += state.reads
        self.assertEqual(fallback, expected)


if __name__ == '__main__':
    unittest.main()
