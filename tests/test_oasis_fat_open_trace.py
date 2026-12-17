from hashlib import sha256
import json
from pathlib import Path
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from oasis_fat_open_trace import ENTRY, EXIT, OPCODES, OpenTrace, is_target, read_path
from oasis_fat_extent_trace import ENTRY as EXTENT_ENTRY, EXIT as EXTENT_EXIT, ExtentTrace

ROM = Path('D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel')
SAVED = (Path(__file__).resolve().parents[1] /
         'docs/research/gd13my-hardware-acceleration/terra-fast-viewer/open-extent-1.probe.json')


class OpenObservation(unittest.TestCase):
    def test_saved_open_and_extent_share_owner_but_do_not_overlap(self):
        data = json.loads(SAVED.read_text(encoding='utf8'))
        opened = next(e['data'] for e in data['events'] if e['event'] == 'fat-open-trace')
        extents = next(e['data'] for e in data['events'] if e['event'] == 'fat-extent-trace')
        self.assertEqual((opened['errors'], opened['unreadable'], opened['unmatched'], opened['pending']), (0, 0, 0, 0))
        self.assertEqual(len(opened['records']), 1)
        extent = next(r for r in extents['records'] if r['first_cluster'] == 322478)
        self.assertEqual(opened['records'][0]['owner_id'], extent['owner_id'])
        self.assertLess(opened['records'][0]['end_ticks'], extent['start_ticks'])
        self.assertFalse(extent['target_open_active'])

    def test_suffix_and_bounded_utf16_read(self):
        data = bytearray(4096)
        raw = '\\Map\\HM_LE_3d.hafp'.encode('utf-16-le') + b'\0\0'
        data[:len(raw)] = raw
        cpu = SimpleNamespace(mem_read=lambda address, length: data[address:address + length])
        with patch('oasis_fat_open_trace.translate', return_value=SimpleNamespace(physical=0)):
            self.assertTrue(is_target(read_path(cpu, 0x1000)))
            self.assertIsNone(read_path(cpu, 0x1001))
        self.assertFalse(is_target('\\other\\HM_LE_3d.hafp'))
        self.assertFalse(is_target('\\Map\\HM_LE_3d.hafp.bak'))

    def test_nested_open_is_not_misattributed_to_target(self):
        extent = ExtentTrace(None, lambda: 0)
        trace = OpenTrace(None, lambda: 0, extent.owner_ids)
        extent.open_context = trace.target_active
        trace.observe(ENTRY, 'a', True, None, 10, 1.0)
        extent.observe(EXTENT_ENTRY, 'a', 10, 322478, None, 11, 1.1)
        trace.observe(ENTRY, 'a', False, None, 12, 1.2)
        self.assertFalse(trace.target_active('a'))
        trace.observe(EXIT, 'a', False, 1, 13, 1.3)
        extent.observe(EXTENT_EXIT, 'a', 10, 0x0fffffff, 0, 20, 2.0)
        trace.observe(EXIT, 'a', False, 2, 21, 2.1)
        self.assertEqual(trace.report()['records'][0]['owner_id'], extent.report()['records'][0]['owner_id'])
        self.assertTrue(extent.report()['records'][0]['target_open_active'])
        self.assertTrue(trace.report()['records'][0]['open_succeeded'])
        self.assertEqual(trace.report()['pending'], 0)

    def test_overflow_stops_pairing(self):
        trace = OpenTrace(None, lambda: 0, {}, capacity=1)
        trace.observe(ENTRY, 'a', True, None, 1, 1.0)
        trace.observe(ENTRY, 'a', False, None, 2, 1.1)
        trace.observe(EXIT, 'a', False, 0, 3, 1.2)
        self.assertTrue(trace.report()['halted'])
        self.assertEqual(trace.report()['records'], [])

    @unittest.skipUnless(ROM.is_file(), 'Pinned stock ROM not available')
    def test_pinned_stock_open_opcodes(self):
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
