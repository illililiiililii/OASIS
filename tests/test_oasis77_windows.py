import unittest
from oasis77_windows import windows


class Windows77(unittest.TestCase):
    def test_fixed_edges(self):
        rows=[(i*10**9,i*32768,1,4,0,128) for i in range(10)]
        blocks=windows(rows,4)
        self.assertEqual(len(blocks),2)
        for b in blocks:
            self.assertEqual((b['speed'],b['packets']),(1,1))
        self.assertRaises(ValueError,windows,rows[0:3]+rows[5:],4)
        self.assertRaises(ValueError,windows,rows[::-1],4)
        self.assertRaises(ValueError,windows,[(1,3),(2,1)],4)
