"""Sector and FAT entry boundaries of the retained OEM media chain."""
import unittest
from check_oasis93_retention import protected, RES, FAT, FIRST, COUNT, SECTOR, END


class Guard(unittest.TestCase):
    def test_data(self):
        for i,n in ((SECTOR,1),(END-1,1),(SECTOR-1,2),(END-1,2)):
            with self.assertRaisesRegex(ValueError,'data'):
                protected(i,bytes(n*512),b'')
        for i in (SECTOR-1,END):
            protected(i,bytes(512),b'')

    def test_both_fats_and_shared_boundary_sectors(self):
        volume=bytes((RES+2*FAT)*512)
        for base in (RES,RES+FAT):
            for pos in (4*FIRST,4*(FIRST+COUNT)-1):
                start=base+pos//512-1
                block=bytearray(1024)
                offset=pos%512+512
                neighbor=offset+(-1 if pos==4*FIRST else 1)
                block[neighbor]=9
                protected(start,block,volume)
                block[offset]=1
                with self.assertRaisesRegex(ValueError,'FAT'):
                    protected(start,block,volume)

    def test_multiple_ranges_must_recover_together(self):
        from check_oasis93_window import Match
        m=Match()
        target=bytes(1024)
        m.track('manager',0,508,b'copy',target)
        m.track('manager',1,0,b'two',target)
        m.track('manager',1,24,b'seq',target)
        self.assertEqual(len(m.missing),3)
        m.write(0,bytes(508)+b'copy'+bytes(512))
        self.assertEqual(len(m.missing),2)
        m.write(1,b'two'+bytes(21)+b'seq'+bytes(485))
        self.assertFalse(m.missing)
        m.write(1,b'two'+bytes(509))
        self.assertEqual(len(m.missing),1)
        with self.assertRaises(ValueError):
            m.write(1,bytes(511))

    def test_extent(self):
        for i,n in ((-1,512),(524287,1024),(0,0),(3,513)):
            with self.assertRaisesRegex(ValueError,'transfer'):
                protected(i,bytes(n),b'')
