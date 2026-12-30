"""Boundary regression for the offline footprint estimate."""
import unittest
from check98_fit import reserve, inverse, predict


class AtlasFootprint(unittest.TestCase):
    def test_last_sector_and_first_overflow(self):
        for name,clusters in [('base',3459),('enhanced',4260),('select89',4260),
                              ('first89',4260),('factory89',1323),('delta89',3459)]:
            with self.subTest(profile=name):
                self.assertEqual(min(reserve(clusters*512)['headroom'][name]),0)
                self.assertEqual(min(reserve(clusters*512+1)['headroom'][name]),-1)

    def test_predictor_resets_per_block(self):
        for n in (4,8,1604,32768):
            raw=(bytes(range(256))*128)[:n]
            for step in (2,n-2):
                self.assertEqual(inverse(predict(raw,step),step),raw)


if __name__=='__main__':
    unittest.main()
