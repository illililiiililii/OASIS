"""Check observational native sampling with synthetic Unicorn blocks."""
import ctypes
import json
from pathlib import Path
import struct
import unittest

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_R0

from gd13my_block_clock import BlockClock
from oasis_irq_mask_sampler import IrqMaskSampler

DLL = Path(__file__).resolve().parents[1] / 'build/oasis-research/oasis-irq-sampler.dll'
SAVED = (Path(__file__).resolve().parents[1] /
         'docs/research/gd13my-hardware-acceleration/terra-fast-viewer/irq-mask-map-1.probe.json')


class SavedIrqSamples(unittest.TestCase):
    def test_saved_service_sample_count(self):
        data = json.loads(SAVED.read_text(encoding='utf8'))
        self.assertTrue(data['conditions']['assist_start'])
        self.assertFalse(data['conditions']['usb'])
        sample = next(e['data'] for e in data['events'] if e['event'] == 'irq-mask-sampler')
        self.assertEqual(sample['eligible'], 2380457)
        self.assertEqual((sample['masked'], sample['unmasked'], sample['errors']), (362, 8936, 0))
        self.assertEqual(sample['masked'] + sample['unmasked'], sample['eligible'] // sample['stride'])


@unittest.skipUnless(DLL.is_file(), 'Requires separately built research IRQ sampler DLL')
class IrqMaskSampling(unittest.TestCase):
    def loop(self, enabled, masked):
        cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        cpu.mem_map(0x10000, 0x1000)
        # Increment and loop with the same branch and service schedule.
        cpu.mem_write(0x10000, struct.pack('<II', 0xe2800001, 0xeafffffd))
        calls = []
        def service(engine, address, size, opaque):
            calls.append((address, size, clock.units))
            clock.service_at = clock.units + 16
        clock = BlockClock(cpu, service, DLL)
        sampler = IrqMaskSampler(clock.library, stride=4)
        sampler.enable(enabled)
        cpu.reg_write(UC_ARM_REG_CPSR, 0x13 | (0x80 if masked else 0))
        cpu.emu_start(0x10000, 0, count=4000)
        result = sampler.report()
        sampler.enable(False)
        return cpu.reg_read(UC_ARM_REG_R0), clock.units, calls, result

    def test_mask_sampling_preserves_results_and_service_order(self):
        for masked in (False, True):
            with self.subTest(masked=masked):
                plain, sampled = self.loop(False, masked), self.loop(True, masked)
                self.assertEqual(plain[:3], sampled[:3])
                report = sampled[3]
                self.assertGreater(report['eligible'], 100)
                self.assertEqual(report['errors'], 0)
                self.assertEqual(report['masked'] + report['unmasked'], report['eligible'] // 4)
                self.assertEqual(report['unmasked' if masked else 'masked'], 0)

    def test_invalid_stride_rejected(self):
        with self.assertRaises(ValueError):
            IrqMaskSampler(ctypes.CDLL(str(DLL)), stride=0)
