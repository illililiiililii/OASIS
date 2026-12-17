"""Synthetic Unicorn check of sparse native block observation."""
import ctypes
import json
from pathlib import Path
import struct
from types import SimpleNamespace
import unittest

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0

from gd13my_block_clock import BlockClock
from oasis_block_sampler import BlockSampler
from oasis_block_sample_summary import summarize

DLL = Path(__file__).resolve().parents[1] / 'build/oasis-research/oasis-block-sampler.dll'
SAVED = (Path(__file__).resolve().parents[1] /
         'docs/research/gd13my-hardware-acceleration/terra-fast-viewer/block-map-1.probe.json')


class SavedBlockSamples(unittest.TestCase):
    def test_phase_groups_are_reproducible(self):
        data = json.loads(SAVED.read_text(encoding='utf8'))
        summary = summarize(data)
        self.assertEqual((summary['eligible'], summary['attempts'], summary['errors']), (2379253, 1161, 0))
        step = summary['groups']['navi-step1-start..navi-step1-end']
        self.assertEqual(step['samples'], 192)
        self.assertEqual(step['module_counts']['exfat.dll'], 62)
        init = summary['groups']['navi-init-map-start..navi-init-map-section-end']
        self.assertEqual(init['samples'], 199)
        self.assertEqual(init['module_counts']['<unresolved>'], 82)

    def test_reject_backwards_sample_clock(self):
        data = json.loads(SAVED.read_text(encoding='utf8'))
        rows = next(event['data']['samples'] for event in data['events'] if event['event'] == 'block-sampler')
        rows[0]['units'] = rows[-1]['units'] + 1
        with self.assertRaisesRegex(ValueError, 'Clock assumptions'):
            summarize(data)


@unittest.skipUnless(DLL.is_file(), 'Requires separate research block sampler DLL')
class BlockSampling(unittest.TestCase):
    def loop(self, enabled):
        cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        cpu.mem_map(0x10000, 0x1000)
        cpu.mem_write(0x10000, struct.pack('<II', 0xe2800001, 0xeafffffd))
        calls = []
        def service(engine, address, size, opaque):
            calls.append((address, size, clock.units))
            clock.service_at = clock.units + 16
        clock = BlockClock(cpu, service, DLL)
        sample = BlockSampler(clock.library, cpu, lambda pa: {'name': 'fixture', 'physical': hex(pa)},
                              stride=4, translator=lambda cpu, va: SimpleNamespace(physical=va))
        sample.enable(enabled)
        cpu.emu_start(0x10000, 0, count=4000)
        report = sample.report()
        sample.enable(False)
        return cpu.reg_read(UC_ARM_REG_R0), clock.units, calls, report

    def test_sampling_preserves_blocks_and_records_current_mapping(self):
        plain, sampled = self.loop(False), self.loop(True)
        self.assertEqual(plain[:3], sampled[:3])
        report = sampled[3]
        self.assertGreater(report['attempts'], 10)
        self.assertEqual(report['attempts'], report['eligible'] // 4)
        self.assertEqual(report['errors'], 0)
        self.assertEqual(report['module_counts'], {'fixture': report['attempts']})
        self.assertTrue(all(row['pc'] == '0x10000' for row in report['samples']))

    def test_translation_failure_does_not_escape_callback(self):
        lib = ctypes.CDLL(str(DLL))
        def fail(*_):
            raise RuntimeError('mapping unavailable')
        sample = BlockSampler(lib, None, lambda *_: None, translator=fail)
        sample._sample(0x10000, 8, 16)
        self.assertEqual(sample.report()['errors'], 1)
