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


    def test_directory_delta_must_explain_the_whole_change(self):
        from check_a011_directory_growth import quantify
        seed=dict(files=1010,directories=1,owned=1011,members=119)
        app=dict(files=1020,directories=2,owned=1022,members=125)
        restored=dict(seed,directories=2,owned=1012)
        rows=[(seed,{'/a':[4]}),(app,{'/a':[4,10]}),(restored,{'/a':[4,10]})]
        self.assertEqual(quantify(rows)['directory_delta_bytes'],512)
        for wrong in (dict(restored,owned=1013),dict(restored,files=1009),dict(restored,members=118)):
            with self.assertRaises(AssertionError):quantify(rows[:2]+[(wrong,{'/a':[4,10]})])
        with self.assertRaises(AssertionError):quantify(rows[:2]+[(restored,{'/b':[4,10]})])

    def test_unchanged_contents_do_not_excuse_unrelated_relocation(self):
        from check_a011_restored_sectors import unchanged_outside
        old={'media':(5,8),'other':(13,17),'empty':()}
        new=dict(old,media=(20,21))
        self.assertEqual(unchanged_outside(old,new,{'media'}),2)
        for other,names in [(dict(new,other=(17,13)),{'media'}),
                            (dict(new,added=()),{'media'}),(new,{'missing'})]:
            with self.assertRaises(ValueError):unchanged_outside(old,other,names)

    def test_reject_mixed_comparisons(self):
        from check_a011_restored_sectors import compare
        for opt in ('r12','r13','profiles'):
            with self.assertRaises(ValueError):compare(**{opt:True},repeat='wrong')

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
