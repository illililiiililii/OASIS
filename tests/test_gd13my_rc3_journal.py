"""Synthetic DiskA3 snapshots, without WinCE or the phone."""
from pathlib import Path
from struct import pack_into
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import audit_gd13my_rc3_journal as journal


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.image = bytearray(5 * 512)
        self.fat = bytearray(7 * 4)
        for n in (2, 3, 4):
            self.chain(n, 0x0fffffff)
        self.event = b'701086 usb_accessory_open 0 0\n'
        self.image[512:512+len(self.event)] = self.event
        self.image[1024:1024+len(journal.GPS_HEADER)] = journal.GPS_HEADER
        pack_into('<12s14xHI', self.image, 0, b'DIAG    LOG\x20', 3, len(self.event))
        pack_into('<12s14xHI', self.image, 32, b'GPS     LOG\x20', 4, len(journal.GPS_HEADER))
        self.patch = patch.multiple(journal, DIAG='/diag.log', GPS='/gps.log')
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def chain(self, n, next_cluster):
        pack_into('<I', self.fat, n * 4, next_cluster)

    def report(self):
        return journal.walk(self.image, self.fat, 0, 7, 2)

    def test_distinct_files(self):
        info = self.report()
        self.assertTrue(info['log_structurally_valid'])
        self.assertEqual(info['prefix_rows'], 1)
        self.assertEqual(info['gps_chain'], [4])
        self.assertEqual(info['diagnostic_chain'], [3])
        self.assertEqual(info['first_gps_header'], -1)

    def test_mixed_tail_without_crosslink(self):
        self.chain(3, 5)
        self.chain(5, 6)
        self.chain(6, 0x0fffffff)
        pack_into('<I', self.image, 28, 538)
        self.image[1536:1536+len(journal.GPS_HEADER)] = journal.GPS_HEADER
        info = self.report()
        self.assertFalse(info['log_structurally_valid'])
        self.assertEqual(info['diagnostic_allocation_with_gps_header'], [5])
        self.assertEqual(info['first_gps_header'], 512)
        self.assertEqual(info['first_nul'], len(self.event))
        self.assertEqual(info['unowned_clusters'], 0)
        self.assertEqual(info['overallocated_files'], 1)

    def test_out_of_range_argument(self):
        bad = b'123 ok 0 4294967296\n'
        self.image[512:512+len(bad)] = bad
        pack_into('<I', self.image, 28, len(bad))
        self.assertFalse(self.report()['log_structurally_valid'])

    def test_incomplete_event(self):
        pack_into('<I', self.image, 28, len(self.event) - 1)
        self.assertFalse(self.report()['log_structurally_valid'])

    def test_shared_or_cyclic_chain(self):
        for link in (2, 3, 4):
            with self.subTest(link=link):
                self.chain(3, link)
                with self.assertRaisesRegex(ValueError, 'shared or cyclic'):
                    self.report()

    def test_truncated(self):
        pack_into('<I', self.image, 28, 513)
        with self.assertRaisesRegex(ValueError, 'exceeds'):
            self.report()

    def test_orphan(self):
        self.chain(6, 0x0fffffff)
        with self.assertRaisesRegex(ValueError, 'unowned'):
            self.report()

    def test_diverging_mirrors(self):
        # One FAT entry differs even though the directory data is untouched.
        total = 32 + 2*512 + 65525
        volume = bytearray(512 * total)
        pack_into('<HBHB', volume, 11, 512, 1, 32, 2)
        pack_into('<IIHHI', volume, 32, total, 512, 0, 0, 2)
        volume[510:512] = b'\x55\xaa'
        volume[32*512+12] ^= 1
        with patch.object(journal, 'snapshot', return_value=(volume, 0, {})):
            with self.assertRaisesRegex(ValueError, 'identical FAT32'):
                journal.audit(None, None)


if __name__ == '__main__':
    unittest.main()
