"""Unit checks for the offline 44.1kHz DMA to 48kHz block association."""
import unittest
from check_a011_overlap import dma_windows


class Transfers(unittest.TestCase):
    def setUp(self):
        self.data=[[1,1,0,0,0,2080],[2,None],[11,11,0,0,0,2080]]

    def test_reset_rounding(self):
        # Each segment gives 2263 frames; continuous conversion would give 4527.
        self.assertEqual(dma_windows(self.data,[2080,2080],4526),
                         [(1,1),(1,1),(1,11),(11,11)])
        with self.assertRaises(AssertionError):dma_windows(self.data,[2080,2080],4527)

    def test_incomplete_or_reordered(self):
        for broken in (self.data[:2],self.data[::-1],self.data[::2],self.data*2):
            with self.assertRaises(AssertionError):dma_windows(broken,[2080,2080],4526)
