from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0
from gd13my_block_clock import BlockClock
from oasis_fat_block_histogram import BASE, FatBlockHistogram, TargetScope
from oasis_fat_extent_trace import ENTRY, EXIT, OPCODES
from unicorn.arm_const import UC_ARM_REG_R6

DLL = Path(__file__).resolve().parents[1] / 'build/oasis-research/oasis-fat-histogram.dll'


class ScopeResearch(unittest.TestCase):
    def test_only_target_scope_is_counted_and_duplicates_halt(self):
        class Cpu:
            def reg_read(self, reg):
                return 17 if reg == UC_ARM_REG_R6 else 322478
        class Histogram:
            def __init__(self): self.enabled = False
            def reset(self): pass
            def enable(self, value=True): self.enabled = bool(value)
            def report(self): return {}
        class Read:
            def __init__(self): self.target = False
            def context_info(self, owner, obj): return {'target_scope': self.target}
        cpu, hist, read = Cpu(), Histogram(), Read()
        scope = TargetScope(cpu, hist, read)
        with patch('oasis_fat_block_histogram.instruction', side_effect=lambda cpu, pc: OPCODES[pc]), \
             patch('oasis_fat_block_histogram.owner_token', return_value=1):
            scope._callback(cpu, ENTRY, 4, None)
            self.assertFalse(hist.enabled)
            read.target = True
            scope._callback(cpu, ENTRY, 4, None)
            self.assertTrue(hist.enabled)
            scope._callback(cpu, EXIT, 4, None)
            self.assertFalse(hist.enabled)
            self.assertEqual(scope.report()['completed'], 1)
            scope._callback(cpu, ENTRY, 4, None)
            self.assertTrue(scope.report()['halted'])
            self.assertEqual(scope.report()['errors'], 1)


@unittest.skipUnless(DLL.is_file(), 'Requires separate research histogram DLL')
class HistogramResearch(unittest.TestCase):
    def run_loop(self, enabled, address):
        cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        cpu.mem_map(address, 0x1000)
        cpu.mem_write(address, struct.pack('<II', 0xe2800001, 0xeafffffd))
        calls = []
        def service(engine, pc, size, opaque):
            calls.append((pc, size, clock.units))
            clock.service_at = clock.units + 16
        clock = BlockClock(cpu, service, DLL)
        histogram = FatBlockHistogram(clock.library)
        histogram.enable(enabled)
        cpu.emu_start(address, 0, count=4000)
        histogram.enable(False)
        return cpu.reg_read(UC_ARM_REG_R0), clock.units, calls, histogram.report()

    def test_enabled_count_preserves_execution_and_service(self):
        baseline, observed = self.run_loop(False, BASE), self.run_loop(True, BASE)
        self.assertEqual(baseline[:3], observed[:3])
        self.assertEqual(baseline[3]['total'], 0)
        self.assertGreater(observed[3]['total'], 0)
        self.assertEqual(observed[3]['outside_or_unaligned'], 0)
        self.assertEqual(observed[3]['rows'], [{'pc': hex(BASE), 'blocks': observed[3]['total']}])

    def test_outside_range_and_reset(self):
        _, _, _, report = self.run_loop(True, 0x10000)
        self.assertGreater(report['total'], 0)
        self.assertEqual(report['outside_or_unaligned'], report['total'])
        self.assertEqual(report['rows'], [])
