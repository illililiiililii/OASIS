"""Bound raw .061 FAT traversal before invoking the filesystem library."""
from struct import pack_into
import unittest

from audit_gd13my_oem_app import verify_chain_accounting


class ChainTests(unittest.TestCase):
    def fixture(self, end=0xfffffff, length=1, root=0xfffffff, tail=None):
        if tail is None:
            tail = 0xfffffff if end == 4 else 0
        data = bytearray(512*6)
        pack_into('<HBHB', data, 11, 512, 1, 1, 2)
        pack_into('<I4xI', data, 36, 1, 2)
        for i in (512,1024):
            pack_into('<III', data, i+8, root, end, tail)
        data[1536:1547]=b'X       BIN'
        pack_into('<HI', data, 1536+26, 3, length)
        return data

    def test_all_eoc_and_reserved_markers(self):
        for high in (0, 0xa0000000, 0xf0000000):
            for low in range(0x0ffffff0, 0x10000000):
                value = high | low
                with self.subTest(link=hex(value)):
                    if low < 0x0ffffff8:
                        with self.assertRaises(ValueError):
                            verify_chain_accounting(self.fixture(end=value), 3)
                    else:
                        self.assertEqual(verify_chain_accounting(self.fixture(end=value, root=value), 3), 2)

    def test_unreachable_allocation(self):
        for tail in (0xfffffff, 4, 0xffffff7, 0xffffff0, 0xa0000005):
            with self.subTest(tail=tail), self.assertRaisesRegex(ValueError, 'unowned'):
                verify_chain_accounting(self.fixture(tail=tail),3)
        self.assertEqual(verify_chain_accounting(self.fixture(tail=0xf0000000),3),2)
        mismatch = self.fixture()
        mismatch[1024+16] = 1
        with self.assertRaisesRegex(ValueError,'FAT disagreement'):
            verify_chain_accounting(mismatch,3)
        with self.assertRaisesRegex(ValueError,'geometry'):
            verify_chain_accounting(self.fixture(),4)

    def test_lengths(self):
        self.assertEqual(verify_chain_accounting(self.fixture(end=4,length=513),3),3)
        self.assertEqual(verify_chain_accounting(self.fixture(end=0xfffffff8),3),2)
        for kw in [dict(end=4),dict(length=513),dict(length=0),dict(end=4,tail=3)]:
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                verify_chain_accounting(self.fixture(**kw),3)

    def test_bad_links_and_directory_cycle(self):
        for end in (0,1,2,3,5,0xfffffe,0xffffff0,0xffffff7):
            with self.subTest(end=end), self.assertRaises(ValueError):
                verify_chain_accounting(self.fixture(end=end),3)
        with self.assertRaises(ValueError):
            verify_chain_accounting(self.fixture(root=2),3)
        sub=self.fixture()
        sub[1536+11]=16
        pack_into('<I',sub,1536+28,0)
        sub[2048:2080]=sub[1536:1568]
        with self.assertRaises(ValueError):
            verify_chain_accounting(sub,3)
