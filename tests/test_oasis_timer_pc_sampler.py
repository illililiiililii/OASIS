"""Synthetic Unicorn MMIO loop: sampling must not change read values or PC."""
import ctypes
import json
from pathlib import Path
import struct
import unittest

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2

from gd13my_block_clock import BlockClock
from gd13my_mmio import GpTimer
from oasis_timer_pc_sampler import TimerPcSampler

DLL = Path(__file__).resolve().parents[1] / 'build/oasis-research/oasis-timer-pc-sampler.dll'
PROBE = (Path(__file__).resolve().parents[1] /
         'docs/research/gd13my-hardware-acceleration/terra-fast-viewer/cal-fault-timer-pc-1.probe.json')
PROBE_LR = PROBE.with_name('cal-fault-timer-lr-1.probe.json')


class SavedTimerSamples(unittest.TestCase):
    def test_saved_periodic_samples_are_bounded_and_ordered(self):
        data = json.loads(PROBE.read_text(encoding='utf8'))
        event = next(event for event in data['events'] if event['event'] == 'timer-pc-sampler')
        rows = event['data']
        self.assertEqual(rows['sample_count'], len(rows['samples']))
        self.assertEqual(rows['sample_count'], rows['selected_reads'] // rows['stride'])
        self.assertEqual(rows['read_errors'], 0)
        self.assertEqual(rows['pc_counts'], {'0x8400c348': rows['sample_count']})
        self.assertEqual([x['read_index'] for x in rows['samples']],
                         list(range(rows['stride'], (rows['sample_count'] + 1) * rows['stride'], rows['stride'])))

    def test_saved_caller_and_interrupt_mask_samples_are_bounded(self):
        data = json.loads(PROBE_LR.read_text(encoding='utf8'))
        event = next(event for event in data['events'] if event['event'] == 'timer-pc-sampler')
        rows = event['data']
        self.assertEqual(rows['sample_count'], rows['selected_reads'] // rows['stride'])
        self.assertEqual(rows['read_errors'], 0)
        self.assertEqual({sample['pc'] for sample in rows['samples']}, {'0x8400c348'})
        self.assertEqual({sample['lr'] for sample in rows['samples']}, {'0x84022ec8'})
        self.assertEqual({sample['cpsr'] for sample in rows['samples']}, {'0x600001d3'})


@unittest.skipUnless(DLL.is_file(), 'Requires locally built research-only sampler DLL')
class TimerSampler(unittest.TestCase):
    def run_loop(self, enabled, prefix=False, uncounted=False):
        cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        cpu.mem_map(0x10000, 0x1000)
        # Optional no-op before ldr tests what Unicorn reports within a block.
        words = ((0xe1a03003, 0xe5901000, 0xe2522001, 0x1afffffb) if uncounted else
                 (0xe1a03003, 0xe5901000, 0xe2822001, 0xeafffffb) if prefix else
                 (0xe5901000, 0xe2822001, 0xeafffffc))
        cpu.mem_write(0x10000, struct.pack('<' + 'I' * len(words), *words))
        clock = BlockClock.__new__(BlockClock)
        clock.library = ctypes.CDLL(str(DLL))
        timer = GpTimer(lambda: 0)
        timer.write(0x28, 4, 0x12345678)
        state = clock.map_gptimer(cpu, 0x20000, 0x1000, lambda *_: None, None, timer, 4500000, 32768)
        self.assertIsNotNone(state)
        sampler = TimerPcSampler(clock.library, stride=8)
        if enabled:
            sampler.enable()
        cpu.reg_write(UC_ARM_REG_R0, 0x20028)
        cpu.reg_write(UC_ARM_REG_LR, 0x23400)
        if uncounted:
            cpu.reg_write(UC_ARM_REG_R2, 1000)
            cpu.emu_start(0x10000, 0x10010)
        else:
            cpu.emu_start(0x10000, 0, count=4000 if prefix else 3000)
        report = sampler.report()
        clock.library.oasis_timer_sampler_enable(0)
        return (cpu.reg_read(UC_ARM_REG_R1), cpu.reg_read(UC_ARM_REG_R2), report)

    def test_sampled_read_pc_and_values_equal_unsampled(self):
        plain = self.run_loop(False)
        sampled = self.run_loop(True)
        self.assertEqual(sampled[:2], plain[:2])
        self.assertEqual(sampled[0], 0x12345678)
        self.assertEqual(plain[2]['sample_count'], 0)
        self.assertGreater(sampled[2]['sample_count'], 100)
        self.assertEqual(sampled[2]['read_errors'], 0)
        self.assertEqual(set(sampled[2]['pc_counts']), {'0x10000'})
        self.assertEqual({sample['lr'] for sample in sampled[2]['samples']}, {'0x23400'})
        self.assertTrue(all(int(sample['cpsr'], 16) & 0x1f == 0x13 for sample in sampled[2]['samples']))
        self.assertEqual(sampled[2]['samples'][0]['read_index'], 8)
        self.assertEqual(sampled[2]['selected_reads'], 1000)

    def test_zero_stride_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'configuration'):
            TimerPcSampler(ctypes.CDLL(str(DLL)), stride=0)

    def test_pc_at_read_when_read_is_not_first_instruction(self):
        sampled = self.run_loop(True, prefix=True)
        self.assertEqual(set(sampled[2]['pc_counts']), {'0x10004'})
        self.assertEqual(sampled[2]['selected_reads'], 1000)

    def test_uncounted_loop_pc_is_reported_without_instruction_count_hook(self):
        sampled = self.run_loop(True, uncounted=True)
        self.assertEqual(sampled[2]['selected_reads'], 1000)
        self.assertEqual(set(sampled[2]['pc_counts']), {'0x10000'})


if __name__ == '__main__':
    unittest.main()
