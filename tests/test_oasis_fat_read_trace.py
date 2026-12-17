from hashlib import sha256
from pathlib import Path
import struct
import unittest

from oasis_fat_open_trace import OpenTrace
from oasis_fat_read_trace import (CREATE_HANDLE, CLOSE, READ, READ_END, SEEK, SEEK_END,
                                  OPCODES, FileReadTrace)

ROM = Path('D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel')


class ReadObservation(unittest.TestCase):
    def setUp(self):
        self.opened = OpenTrace(None, lambda: 0, {})
        self.trace = FileReadTrace(None, lambda: 0, self.opened)

    def test_context_identity_owner_nesting_and_close(self):
        self.trace.capture_create('a', 0x1234)
        self.trace.register('a', 0x1234)
        self.trace.begin('a', READ, 0x1234, 0x5555, 1, 1.0)
        self.assertTrue(self.trace.target_active('a', 0x5555))
        self.assertFalse(self.trace.target_active('b', 0x5555))
        self.assertFalse(self.trace.target_active('a', 0x6666))
        self.assertEqual(self.trace.context_info('a', 0x5565),
                         {'target_scope': True, 'direct_match': False, 'small_delta': 16})
        self.assertIsNone(self.trace.context_info('a', 0x1000000)['small_delta'])
        self.trace.begin('a', SEEK, 0x9999, None, 2, 1.1)
        self.assertFalse(self.trace.target_active('a', 0x5555))
        self.assertFalse(self.trace.context_info('a', 0x5555)['target_scope'])
        self.trace.end('a', SEEK_END, 1, 3, 1.2)
        self.assertTrue(self.trace.target_active('a', 0x5555))
        self.trace.close(0x1234)
        self.assertFalse(self.trace.target_active('a', 0x5555))
        self.trace.end('a', READ_END, 1, 4, 2.0)
        data = self.trace.report()
        self.assertEqual((data['verified_opens'], data['target_closes'], data['errors']), (1, 1, 0))
        self.assertEqual(len(data['records']), 1)
        self.assertNotIn('context', data['records'][0])

    def test_mismatch_and_duplicate_creation_never_register(self):
        self.trace.capture_create('a', 0x1234)
        self.trace.register('a', 0x5678)
        self.trace.capture_create('b', 0x1234)
        self.trace.capture_create('b', 0x1234)
        self.trace.register('b', 0x1234)
        self.assertEqual(self.trace.files, {})
        self.assertEqual(self.trace.report()['unverified_opens'], 2)

    def test_read_size_is_preserved_only_for_verified_target(self):
        self.trace.capture_create('a', 0x1234)
        self.trace.register('a', 0x1234)
        self.trace.begin('a', READ, 0x1234, 0x5555, 1, 1.0, 4096)
        self.trace.end('a', READ_END, 1, 2, 2.0)
        self.assertEqual(self.trace.report()['records'][0]['requested_bytes'], 4096)
        self.assertEqual(self.trace.report()['records'][0]['kind'], 'read')

    def test_unmatched_read_stops_observation(self):
        self.trace.begin('a', READ, 0x1234, None, 1, 1.0)
        self.trace.end('a', SEEK_END, 0, 2, 1.1)
        self.assertTrue(self.trace.report()['halted'])
        self.assertEqual(self.trace.report()['unmatched'], 1)

    @unittest.skipUnless(ROM.is_file(), 'Pinned stock ROM not available')
    def test_pinned_driver_and_manager_opcodes(self):
        from inspect_ce import inspect_rom
        from verify_gd13my_ddi7 import module_details
        image = ROM.read_bytes()
        self.assertEqual(sha256(image).hexdigest(),
                         '272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e')
        rom, read = inspect_rom(image, include_reader=True)
        for name, pcs in (('fsdmgr.dll', (CREATE_HANDLE,)),
                          ('exfat.dll', (CLOSE, READ, READ_END, SEEK, SEEK_END))):
            module = module_details(next(row for row in rom['contents'] if row['name'].lower() == name), read)
            if name == 'fsdmgr.dll':
                symbol = next(e for e in module['exports'] if e['name'] == 'FSDMGR_CreateFileHandle')
                self.assertEqual(int(module['virtual_base'], 16) + int(symbol['rva'], 16), CREATE_HANDLE)
            section = module['sections'][0]
            runtime, stored = int(section['runtime_va'], 16), int(section['stored_va'], 16)
            for pc in pcs:
                raw, _ = read(stored + pc - runtime, 4)
                self.assertEqual(struct.unpack('<I', raw)[0], OPCODES[pc])
