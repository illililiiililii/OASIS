import unittest

from oasis71_credit import reconcile


class Credit71(unittest.TestCase):
    def test_pending_worker_at_stop(self):
        rows = [
            (1, 3, 0x8001), (1, 3, 1), (1, 4, 0x8001), (1, 4, 0),
            (70, 4, 0x8004), (2, 3, 0x8004), (1, 3, 0),
            (1, 3, 0x8002), (102, 3, 1), (1, 4, 0x8002),
            (1, 4, 0x8001), (1, 4, 0), (2, 4, 0x8004)
        ]
        v, a, b = reconcile([(i, 0, *r, 0) for i, r in enumerate(rows)])
        self.assertEqual((v["worker"], v["pending"], v["ack"]), (1, 1, 1))
        self.assertEqual((a["ack"], a["pending"], b["pending"]), (0, 1, 0))
        self.assertNotIn("end", b)

    def test_no_credit_across_stop(self):
        for r in [(2, 3, 0x8004), (1, 3, 0)]:
            with self.assertRaises(ValueError):
                reconcile([(0, 0, 1, 3, 0x8001, 6), (1, 0, 1, 3, 0x8002, 2), (2, 0, *r, 0)])
