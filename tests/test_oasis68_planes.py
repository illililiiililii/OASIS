import unittest

from oasis68_planes import classify, lines


class Plane(unittest.TestCase):
    def test_row_proof(self):
        prior = bytes(1152000)
        final = b"x" * 1152000
        mix = prior[: 2400 * 100] + b"y" * 2400 + final[2400 * 101 :]
        self.assertEqual(
            classify(lines(prior), lines(mix), lines(final)),
            {"shared": 0, "old": 25, "new": 379, "other": 1},
        )
        self.assertTrue(classify((), (), ())["unavailable"])
