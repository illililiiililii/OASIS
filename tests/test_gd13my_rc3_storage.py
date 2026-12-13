"""Small synthetic corruptions for the synthetic no-format audit."""
from hashlib import sha256
from pathlib import Path
from struct import pack, pack_into
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import verify_gd13my_rc3_storage as storage
import verify_gd13my_rc28_geometry as geometry


class AuditTests(unittest.TestCase):
    def setUp(self):
        limit = patch.object(storage, 'LIMIT', 8)
        limit.start()
        self.addCleanup(limit.stop)
        self.disk = bytearray(storage.DATA + 6 * 512)
        for i, value in enumerate([0xffffff8] + [0xfffffff] * 4):
            self.fat(i, value)
        pack_into('<12s14xHI', self.disk, storage.DATA, b'APPLICAT   \x10', 3, 0)
        self.entry = storage.DATA + 512
        pack_into('<12s14xHI', self.disk, self.entry, b'TEST    BIN\x20', 4, 1)
        self.disk[storage.DATA + 1024] = 122
        self.files = {'/applicat/test.bin': sha256(b'z').hexdigest()}

    def fat(self, index, value):
        for offset in (0, storage.FAT_BYTES):
            pack_into('<I', self.disk, offset + 4 * index, value)

    def test_good_and_bad_marker(self):
        info, dirs = storage.check_image(self.disk, self.files, None, False)
        self.assertEqual((info['owned_clusters'], info['unowned_clusters']), (3, 0))
        with self.assertRaisesRegex(ValueError, 'marker'):
            storage.check_image(self.disk, self.files, dirs, True)

    def test_mirror(self):
        self.disk[storage.FAT_BYTES + 16] ^= 1
        with self.assertRaisesRegex(ValueError, 'mirrors'):
            storage.inventory(self.disk)

    def test_identical_mirrors_with_orphan(self):
        self.fat(5, 0xfffffff)
        with self.assertRaisesRegex(ValueError, 'unowned'):
            storage.inventory(self.disk)

    def test_cycle_shared_free_and_range(self):
        for target in (4, 2, 0, 8):
            self.fat(4, target)
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, 'cyclic'):
                storage.inventory(self.disk)

    def test_truncated(self):
        pack_into('<I', self.disk, self.entry + 28, 513)
        with self.assertRaisesRegex(ValueError, 'Truncated'):
            storage.inventory(self.disk)

    def test_duplicate(self):
        self.disk[self.entry+32:self.entry+64] = self.disk[self.entry:self.entry+32]
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            storage.inventory(self.disk)

    def test_payload(self):
        self.disk[storage.DATA + 1024] ^= 1
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            storage.check_image(self.disk, self.files, None, False)

    def test_invalid_long_name(self):
        with self.assertRaisesRegex(ValueError, 'checksum'):
            storage.decode_name(b'TEST    BIN', [bytes([65]) + bytes(31)])

    def test_disallowed_writes(self):
        parts = [{}, {}, {'lba': [7997438, 8128509]}]
        for off, stage in [(0, 'apply'), (4098, 'apply'), (5120, 'cold-candidate'),
                           (526336, 'rollback-apply'), (7997438 - geometry.DISK_START_LBA, 'apply')]:
            lba = geometry.DISK_START_LBA + off
            with self.subTest(off=off), self.assertRaises(ValueError):
                geometry.check_ranges([[lba, lba]], parts, stage)

    def test_sector_journal(self):
        lba = geometry.DISK_START_LBA + storage.FIRST_FAT
        record = pack('<I', lba) + bytes(512)
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'writes.bin'
            for bad in (record[:-1], record + b'z', pack('<I', lba+1) + bytes(512)):
                path.write_bytes(bad)
                with self.assertRaises(ValueError):
                    storage.replay(path.parent, [[lba, lba]], bytearray(512))

    def test_cold_seed_usb_and_write_failures(self):
        parts = [dict(index=i, lba=[7997438, 8128509]) for i in range(3)]
        report = dict(overlay_lba_ranges=[[7997438, 7997438]],
                      media=dict(write_outcomes={'started': 1, 'completed': 1},
                                 disk_start_lba=geometry.DISK_START_LBA, changed_sectors=1),
                      internal_partitions=[dict(p, overlay_sectors=int(p['index'] == 2)) for p in parts],
                      rom_sha256=geometry.ROM_SHA, stop='guest_stopped', update_seed_sectors=12,
                      settings_seed_sectors=0, recovery_seed_sectors=0, write_scope='volatile',
                      compact_diska=True, stock_launcher=True, virtual_recovery_input=False,
                      disk_write_errors=0, serial_capture=dict(total_bytes=1, retained_bytes=1, truncated_bytes=0),
                      usb_storage=None, stock_menu={'menu_rendered': True})
        def run(**overrides):
            return storage.validate_stage(dict(report, **overrides), b'x', parts, 'cold-candidate', 12)
        self.assertEqual(run(), [0, 0, 1])
        for values in (dict(usb_storage=True), dict(update_seed_sectors=11), dict(settings_seed_sectors=1),
                       dict(write_scope='image'), dict(disk_write_errors=1), dict(stock_menu={})):
            with self.subTest(overrides=values), self.assertRaises(ValueError):
                run(**values)
