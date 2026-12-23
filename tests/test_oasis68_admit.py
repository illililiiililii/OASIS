import unittest

from oasis66_ledger import ledger


def record(*tail):
    rows = [
        (1, 0x8001, 0),
        (1, 1, 0),
        (2, 0x8004, 0),
        (1, 0, 0),
        (74, 0, 1382),
        (78, 0, 1372),
        (79, 0, 4096),
        (11, 4096, 20),
        *tail,
    ]
    return [(i, i, k, 4, a, b, 1, 1) for i, (k, a, b) in enumerate(rows)]


class Admission(unittest.TestCase):
    def test_rejection_only_with_positive_marker(self):
        end = [(85, 0, 0), (86, 0, 0)]
        data = ledger(record((96, 0, 0), *end))
        self.assertEqual(data["preempted_before_enqueue"], [(1, 0)])
        self.assertEqual((data["peak"], data["grants"], data["decoded"]), (0, 0, 1))
        for bad in (
            end,
            [(96, 1, 0), *end],
            [(96, 0, 1), *end],
            [(96, 0, 0)],
            [(96, 0, 0), (96, 0, 0), *end],
            [(96, 0, 0), (2, 0x8004, 0), *end],
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ledger(record(*bad))

    def test_admitted_without_credit(self):
        data = ledger(record((85, 0, 1), (86, 0, 0)))
        self.assertNotIn("preempted_before_enqueue", data)
        self.assertEqual(data["discarded_before_stop"], 1)
