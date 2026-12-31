"""DMA clock breaks invalidate elapsed-silence measurements."""
import unittest
from check_a011_stopped import boundary


class Stopped(unittest.TestCase):
    def setUp(self):
        self.e=[[i,0] for i in (1,2,3)]+[[4,None]]+[[i,1] for i in range(5,11)]
        self.p=[6240,12480]

    def test_period_boundary(self):
        self.assertEqual(boundary(self.e,self.p,2),(6240,3,4,5))

    def test_bad_lengths(self):
        for p in ([1,1],[4160,14560]):
            with self.assertRaises(ValueError):boundary(self.e,p,2)

    def test_order_or_missing_evidence(self):
        for events in (self.e[::-1],self.e[:3]+self.e[4:],self.e[:4]+self.e[3:]):
            with self.assertRaises(ValueError):boundary(events,self.p,2)
        with self.assertRaises(ValueError):boundary(self.e,self.p,6)
        with self.assertRaises(ValueError):boundary(self.e,self.p,3)
