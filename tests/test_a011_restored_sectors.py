"""Sector classification never excuses a different active record."""
from struct import pack_into
from unittest import TestCase

from check_a011_restored_sectors import directory_differences,kind


class RestoredSectors(TestCase):
    def test_count_every_shift_even_if_run_count_did_not_change(self):
        from check_a011_restored_sectors import movements
        start={'x':(3,4,8,9,10),'y':(7,)}
        other={'x':(4,5,8,9,10),'y':(7,)}
        row,=movements(start,other)
        self.assertEqual(row['extents'],[2,2])
        self.assertEqual(row['changes'],[[0,3],[1,2]])
        with self.assertRaises(ValueError):movements(start,{'x':(4,5,8,9,10)})
        with self.assertRaises(ValueError):movements(start,other|{'x':(4,5)})


    def test_allocation_boundaries(self):
        raw=bytearray(3073*512)
        pack_into('<I',raw,3072*512+12,0x0fffffff)
        for sector,expected in ((0,'reserved'),(3071,'reserved'),(3072,'fat'),(12287,'fat'),
                                (12288,'directory'),(12289,'file'),(12290,'free')):
            with self.subTest(sector=sector):
                self.assertEqual(kind(sector,raw,{2}),expected)

    def test_active_deleted_and_long_names(self):
        for head,prefix in ((0x41,'active_'),(0xe5,'deleted_')):
            old=bytearray(512)
            old[480]=head
            new=old.copy()
            for offset in (14,15,26,31):new[480+offset]=1
            self.assertEqual(list(directory_differences(old,new)),
                             [prefix+field for field in ('creation_time','start_low','size')])
            old[491]=new[491]=15
            self.assertEqual(list(directory_differences(old,new)),['empty_or_long_name'])
            new[480]=0
            self.assertEqual(list(directory_differences(old,new)),['entry_type_or_name'])
