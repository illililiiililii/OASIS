"""Research stack sampler tests use synthetic instructions and RAM only."""
import ctypes
import json
from pathlib import Path
import struct
from types import SimpleNamespace
import unittest

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R7, UC_ARM_REG_SP

from gd13my_block_clock import BlockClock
from gd13my_mmio import GpTimer
from oasis_timer_stack_sampler import TimerStackSampler

DLL = Path(__file__).resolve().parents[1] / 'build/oasis-research/oasis-timer-stack-sampler.dll'
SAVED = (Path(__file__).resolve().parents[1] /
         'docs/research/gd13my-hardware-acceleration/terra-fast-viewer/cal-fault-stack-1.probe.json')


class SavedStackSamples(unittest.TestCase):
    def test_sample_count_and_synthetic_fault_are_preserved(self):
        data = json.loads(SAVED.read_text(encoding='utf8'))
        self.assertTrue(data['conditions']['calibration_drop_second_test'])
        self.assertTrue(data['conditions']['calibration_retry_fault_test'])
        self.assertFalse(data['conditions']['usb'])
        sample = next(e['data'] for e in data['events'] if e['event'] == 'timer-stack-sampler')
        self.assertEqual(sample['attempts'], sample['selected_reads'] // sample['stride'])
        self.assertEqual(sample['register_errors'], 0)
        self.assertEqual(sample['categories'], {'candidate': 81})
        self.assertEqual(sample['candidate_callers'], {'0x8401ff44': 81})


@unittest.skipUnless(DLL.is_file(), 'Requires separate research-only stack sampler DLL')
class StackSampler(unittest.TestCase):
    def setUp(self):
        self.cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        self.cpu.mem_map(0x8400c000, 0x1000)
        self.cpu.mem_map(0x30000, 0x1000)
        self.clock = BlockClock.__new__(BlockClock)
        self.clock.library = ctypes.CDLL(str(DLL))
        self.sampler = TimerStackSampler(self.clock.library, self.cpu,
            lambda address, length: 0x30000 <= address and address + length <= 0x31000,
            stride=8, translator=lambda cpu, va: SimpleNamespace(physical=va))

    def tearDown(self):
        self.clock.library.oasis_stack_enable(0)

    def test_matching_stack_and_negative_controls(self):
        self.cpu.mem_write(0x30818, struct.pack('<II', 0x84022ec8, 0x8401ff44))
        self.sampler._sample(0x8400c348, 0x84022ec8, 0x30800, 0x13)
        self.sampler._sample(0, 0x84022ec8, 0x30800, 0x13)
        self.sampler._sample(0x8400c348, 0x84022ec8, 0x30800, 0x12)
        self.sampler._sample(0x8400c348, 0x84022ec8, 0x30801, 0x13)
        self.sampler._sample(0x8400c348, 0x84022ec8, 0x40000, 0x13)
        self.cpu.mem_write(0x30818, struct.pack('<II', 0, 0x8401ff44))
        self.sampler._sample(0x8400c348, 0x84022ec8, 0x30800, 0x13)
        self.cpu.mem_write(0x30818, struct.pack('<II', 0x84022ec8, 0xdeadbeef))
        self.sampler._sample(0x8400c348, 0x84022ec8, 0x30800, 0x13)
        report = self.sampler.report()
        self.assertEqual(report['candidate_callers'], {'0x8401ff44': 1})
        self.assertEqual(report['categories'], {'candidate': 1, 'different_pc_or_lr': 1,
            'different_mode': 1, 'invalid_sp': 1, 'stack_unmapped_or_not_ram': 1, 'saved_lr_mismatch': 1,
            'caller_outside_rom': 1})

    def test_native_callback_sees_stack_after_prologue(self):
        # Same push layout as the pinned ROM, followed by a timer load and pop.
        code = bytes.fromhex('f0432de9 287093e5 f043bde8 012052e2 faffff1a')
        self.cpu.mem_write(0x8400c348, code)
        self.cpu.mem_write(0x30800, struct.pack('<I', 0x8401ff44))
        timer = GpTimer(lambda: 0)
        timer.write(0x28, 4, 0x12345678)
        state = self.clock.map_gptimer(self.cpu, 0x20000, 0x1000, lambda *_: None,
                                       None, timer, 4500000, 32768)
        self.assertIsNotNone(state)
        self.cpu.reg_write(UC_ARM_REG_SP, 0x30800)
        self.cpu.reg_write(UC_ARM_REG_LR, 0x84022ec8)
        self.cpu.reg_write(UC_ARM_REG_R2, 1000)
        self.cpu.reg_write(UC_ARM_REG_R3, 0x20000)
        self.sampler.enable()
        self.cpu.emu_start(0x8400c348, 0x8400c35c)
        report = self.sampler.report()
        self.assertEqual(report['selected_reads'], 1000)
        self.assertEqual(report['candidate_callers'], {'0x8401ff44': 125})
        self.assertEqual(report['register_errors'], 0)
        # The pop restores r7, while the stack pointer and timer backing data survive.
        self.assertEqual(self.cpu.reg_read(UC_ARM_REG_SP), 0x30800)
        self.assertEqual(timer.read(0x28, 4), 0x12345678)

    def test_zero_stride_rejected(self):
        with self.assertRaises(ValueError):
            TimerStackSampler(self.clock.library, self.cpu, lambda *_: False, stride=0)

    def test_translation_failure_is_counted_without_leaking_stack(self):
        def fail(*_):
            raise RuntimeError('translation unavailable')
        self.sampler.translator = fail
        self.sampler._sample(0x8400c348, 0x84022ec8, 0x30800, 0x13)
        self.assertEqual(self.sampler.report()['categories'], {'read_error': 1})
        self.assertEqual(self.sampler.report()['candidate_callers'], {})
