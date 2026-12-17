"""Read-only FAT extent observer pairing and pinned stock opcodes."""
from hashlib import sha256
from pathlib import Path
import struct
import unittest

from oasis_fat_extent_trace import ENTRY, EXIT, OPCODES, ExtentTrace
from oasis_fat_phase_summary import summarize

ROM = Path('D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel')


class ExtentObserver(unittest.TestCase):
    def test_only_selected_cluster_receives_boundary_profile(self):
        trace = ExtentTrace(None, lambda: 0, threshold_s=0)
        samples = iter(({'poll': 1}, {'poll': 3}))
        trace.profile_cluster = 2
        trace.profile_snapshot = lambda: next(samples)
        trace.observe(ENTRY, 'a', 1, 1, None, 1, 1.0)
        trace.observe(EXIT, 'a', 1, 9, 0, 2, 2.0)
        trace.observe(ENTRY, 'a', 2, 2, None, 3, 3.0)
        trace.observe(EXIT, 'a', 2, 9, 0, 4, 4.0)
        first, second = trace.report()['records']
        self.assertNotIn('phase_begin', first)
        self.assertEqual(second['phase_begin'], {'poll': 1})
        self.assertEqual(second['phase_end'], {'poll': 3})

    def test_profile_summary_requires_complete_monotonic_counters(self):
        record = {'first_cluster': 2, 'target_fsd_read_scope': True,
                  'host_start': 1.0, 'host_end': 3.0,
                  'phase_begin': {'poll': {'calls': 4, 'wall_ns': 10}},
                  'phase_end': {'poll': {'calls': 9, 'wall_ns': 30}}}
        data = {'errors': 0, 'dropped': 0, 'unmatched': 0, 'pending': 0,
                'halted': False, 'records': [record]}
        probe = {'events': [{'event': 'fat-extent-trace', 'data': data}]}
        self.assertEqual(summarize(probe, 2)['counters']['poll']['calls'], 5)
        record['phase_end']['poll']['calls'] = 3
        with self.assertRaises(ValueError):
            summarize(probe, 2)

    def test_read_scope_is_not_confused_with_direct_object_identity(self):
        trace = ExtentTrace(None, lambda: 0, threshold_s=0)
        trace.read_context = lambda owner, obj: {'target_scope': True, 'direct_match': False, 'small_delta': 16}
        trace.observe(ENTRY, 'a', 1, 10, None, 1, 1.0)
        trace.observe(EXIT, 'a', 1, 11, 0, 2, 2.0)
        record = trace.report()['records'][0]
        self.assertTrue(record['target_fsd_read_scope'])
        self.assertFalse(record['target_read_active'])
        self.assertEqual(record['object_delta_bytes'], 16)

    def test_pairs_by_thread_and_object_and_applies_threshold(self):
        trace = ExtentTrace(None, lambda: 0, threshold_s=0.05)
        trace.observe(ENTRY, 'a', 1, 322478, None, 100, 1.0)
        trace.observe(ENTRY, 'b', 1, 10, None, 110, 1.1)
        trace.observe(EXIT, 'b', 1, 11, 0, 120, 1.12)
        trace.observe(EXIT, 'a', 1, 601585, 0, 200, 2.0)
        trace.observe(EXIT, 'c', 2, 1, 0, 300, 3.0)
        data = trace.report()
        self.assertEqual((data['starts'], data['ends'], data['unmatched'], data['pending']), (2, 3, 1, 0))
        self.assertEqual(data['records'][0]['first_cluster'], 322478)
        self.assertEqual(data['records'][0]['last_cluster'], 601585)
        self.assertEqual(data['records'][0]['object_id'], 0)
        self.assertNotIn('owner', data['records'][0])

    def test_overflow_halts_pairing_instead_of_matching_wrong_calls(self):
        trace = ExtentTrace(None, lambda: 0, capacity=1)
        trace.observe(ENTRY, 'a', 1, 10, None, 1, 1.0)
        trace.observe(ENTRY, 'a', 1, 20, None, 2, 1.1)
        trace.observe(EXIT, 'a', 1, 30, 0, 3, 2.0)
        data = trace.report()
        self.assertTrue(data['halted'])
        self.assertEqual(data['records'], [])
        self.assertEqual(data['pending'], 0)

    @unittest.skipUnless(ROM.is_file(), 'Pinned stock ROM not available')
    def test_exact_stock_instructions(self):
        from inspect_ce import inspect_rom
        from verify_gd13my_ddi7 import module_details
        image = ROM.read_bytes()
        self.assertEqual(sha256(image).hexdigest(),
                         '272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e')
        rom, read = inspect_rom(image, include_reader=True)
        module = module_details(next(row for row in rom['contents'] if row['name'].lower() == 'exfat.dll'), read)
        section = module['sections'][0]
        runtime, stored = int(section['runtime_va'], 16), int(section['stored_va'], 16)
        for pc in (ENTRY, EXIT):
            raw, _ = read(stored + pc - runtime, 4)
            self.assertEqual(struct.unpack('<I', raw)[0], OPCODES[pc])
