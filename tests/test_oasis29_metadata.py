"""OASIS metadata gate negative controls on anonymous memory only."""
import mmap
from struct import pack_into
import unittest

from audit_gd13my_oem_app import verify_diska_metadata, verify_raw_chains


class DiskAMetadata(unittest.TestCase):
    def setUp(self):
        d = self.disk = mmap.mmap(-1, 524288*512)
        self.addCleanup(d.close)
        pack_into('<HBHB',d,11,512,1,3072,2)
        d[21]=0xf8
        pack_into('<IIIIHH',d,32,524288,4608,0,2,1,6)
        d[510:512]=b'\x55\xaa'
        d[3072:3584]=d[:512]
        for j in (1,7):
            pack_into('<I',d,512*j,0x41615252)
            pack_into('<III',d,512*j+484,0x61417272,0xffffffff,0xffffffff)
            pack_into('<I',d,512*j+508,0xaa550000)
        self.entries(0xffffff8,0xfffffff)

    def entries(self,first,second):
        for i in (3072,7680):
            pack_into('<III',self.disk,512*i,first,second,0xfffffff)

    def test_empty_root_and_equal_corruption(self):
        self.assertEqual(verify_raw_chains(self.disk,512000),1)
        for a,b in ((210132,0xfffffff),(0xffffff8,0x7ffffff),(0xffffff8,0xbffffff)):
            self.entries(a,b)
            with self.assertRaisesRegex(ValueError,'reserved FAT'):
                verify_raw_chains(self.disk,512000)

    def test_bad_metadata(self):
        for index in (3072+44,512,7*512+484,7*512+511,7680*512):
            self.disk[index]^=1
            with self.assertRaises(ValueError):
                verify_diska_metadata(self.disk)
            self.disk[index]^=1
        for pos,value in [(488,512001),(492,512002),(492,1)]:
            pack_into('<I',self.disk,512+pos,value)
            with self.assertRaisesRegex(ValueError,'FSInfo'):
                verify_diska_metadata(self.disk)
            pack_into('<I',self.disk,512+pos,0xffffffff)

    def test_short_volume(self):
        with self.assertRaisesRegex(ValueError,'size'):
            verify_raw_chains(self.disk[:512*6],3)

    def test_budget_and_physical_end_are_distinct(self):
        from oasis29_interlock import END, LIMIT, occupied
        block=bytearray(512)
        pack_into('<I',block,0,END-1)
        self.assertEqual(occupied(block,LIMIT//128),1)
        self.assertEqual(occupied(block,END//128),1)
        for target in (1,END,0xffffff7):
            pack_into('<I',block,0,target)
            with self.assertRaisesRegex(ValueError,'target'):
                occupied(block,1)
        block[:]=bytes(512)
        pack_into('<I',block,4*(END%128),0xffffff8)
        with self.assertRaisesRegex(ValueError,'padding'):
            occupied(block,END//128)
