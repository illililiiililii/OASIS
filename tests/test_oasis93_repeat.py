"""Predict a possible cleanup count without treating it as a completion condition."""
import unittest
from check_oasis93_repeat import sectors


class ManagerGeometry(unittest.TestCase):
    def test_every_offset_within_a_fat_sector(self):
        for size in (495104,496128):
            for h in range(1000,1128):
                touched={i//128 for i in range(h,h+size//512)}
                self.assertEqual(sectors(h,size),dict(
                    head=h,clusters=size//512,fat_sectors_per_copy=len(touched),
                    predicted_commands=3+2*len(touched)))

    def test_wrong_or_discontiguous(self):
        for args in ((True,495104),(0,495104),(201645,495103),(511099,495104),(167551,496128)):
            with self.assertRaises(ValueError):
                sectors(*args)

    def test_same_stock_body_different_cleanup(self):
        self.assertEqual(sectors(1509,495104)['predicted_commands'],21)
        self.assertEqual(sectors(201645,495104)['predicted_commands'],19)
        self.assertEqual(sectors(323923,496128)['predicted_commands'],21)
