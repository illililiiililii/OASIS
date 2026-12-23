import unittest

from oasis69_overlap import overlap


class Windows(unittest.TestCase):
    def test_overlap(self):
        events = [
            (1, 78, 4),
            (3, 76, 1),
            (6, 79, 4),
            (8, 78, 4),
            (12, 79, 4),
            (13, 76, 1),
        ]
        rows = [(t, 0, k, c) for t, k, c in events]
        r = overlap(rows, [(2, 4), (5, 10), (12, 13)])
        self.assertEqual(
            (r["intersection_ms"], r["overlapping_aac"], r["usb_returns_inside"]),
            (5e-6, 2, 1),
        )
        for bad in [[], [(5, 3)], [(2, 6), (4, 7)], [(1, 15)], [(0, 1)] * 1025]:
            with self.assertRaises(ValueError):
                overlap(rows, bad)
        for bad in [
            rows[1:],
            rows[:2],
            rows[::-1],
            rows + [(14, 0, 92, 3)],
            rows[:1] * 2,
        ]:
            with self.assertRaises(ValueError):
                overlap(bad, [(1, 2)])
