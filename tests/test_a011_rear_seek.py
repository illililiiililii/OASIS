import unittest
from check_a011_rear_seek import span


class LogicalSeek(unittest.TestCase):
    def test_cluster_boundaries(self):
        self.assertEqual(span([(127,130)],0,129),[(0,2)])
        self.assertEqual(span([(127,130)],1,128),[(1,1)])

    def test_wrap_and_subrange(self):
        layout=[(394752,941),(5,1501),(11480,1223)]
        self.assertEqual(span(layout,940,941),[(3091,3091),(0,0)])
        self.assertEqual(span(layout,941,2441),[(0,11)])
        self.assertEqual(span(layout,2442,2442),[(89,89)])

    def test_invalid_intervals(self):
        for lower,upper in ((-1,1),(0,9),(3,2)):
            with self.assertRaises(ValueError):
                span([(5,9)],lower,upper)
        with self.assertRaises(ValueError):
            span([(1,9)],0,1)
