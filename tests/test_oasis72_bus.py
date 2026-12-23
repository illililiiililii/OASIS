import unittest

from oasis72_bus import residence


class HostWindow(unittest.TestCase):
    def test_clipped_duplex_and_exception(self):
        rows = [(t * 1000000, 0, kind, ch) for t, kind, ch in (
            (1,75,1), (3,75,2), (5,76,1), (8,77,2),
            (12,75,1), (25,76,1))]
        self.assertEqual(residence(rows, 2000000, 15000000),
                         dict(neither=4, read=4, write=3, both=2, longest_idle=4))

    def test_rejects_unpaired_and_negative(self):
        for rows in ([(3,0,77,1)], [(2,0,75,2)] * 2, [(3,0,75,1), (2,0,76,1)]):
            with self.assertRaises(ValueError):
                residence(rows, 0, 4)

    def test_idle_tail(self):
        self.assertEqual(residence([(2,0,75,1),(3,0,76,1)], 1, 8)["longest_idle"], 5e-6)

    def test_only_last_ack_and_subsequent_stop(self):
        from oasis72_bus import tail

        rows = [
            (1, 0, 2, 3, 0x8004, 0),
            (2, 0, 1, 4, 0x8002, 0),
            (3, 0, 2, 3, 0x8004, 0),
            (4, 0, 1, 4, 0, 12),
            (5, 0, 87, 4, 7, 8),
            (6, 0, 1, 4, 0x8002, 0),
            (7, 0, 1, 4, 0x8001, 0),
        ]
        self.assertIsNone(tail(rows, 0, 6))
        report = tail(rows, 0, 8)
        self.assertEqual(report["data"], 1)
        self.assertEqual(report["pending_eight"], 1)
        self.assertEqual(report["duration_ms"], 3e-6)
        self.assertEqual(report["restarts"], 1)
