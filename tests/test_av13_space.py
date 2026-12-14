from itertools import combinations, product
import unittest

from av13_space import runs, run_floor, screen


class Space(unittest.TestCase):
    def test_small_allocations(self):
        for occupied in product((0, 1), repeat=8):
            extents = list(runs(occupied))
            if not extents:
                continue
            free = [i for i, x in enumerate(occupied) if not x]
            for count in range(len(free) + 1):
                worst = min(max(runs(x or i in taken for i, x in enumerate(occupied)), default=0)
                            for taken in combinations(free, count))
                self.assertEqual(run_floor(extents, count), worst)

    def test_boundary(self):
        self.assertFalse(screen([10], [7])["reject"])
        self.assertTrue(screen([9], [7])["reject"])
        self.assertTrue(screen([5, 5], [7])["reject"])
        self.assertTrue(screen([189582], [96251], 1)["reject"])
        self.assertFalse(screen([96251, 96251], [96251], 1)["reject"])
        for extents, sizes, reserve in (([], [1], 0), ([1], [], 0), ([3], [1], -1)):
            with self.assertRaises(ValueError):
                screen(extents, sizes, reserve)
