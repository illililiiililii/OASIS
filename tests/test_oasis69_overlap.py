import unittest

from oasis69_overlap import overlap


class Windows(unittest.TestCase):
    def test_rejoin_after_full_retirement_only(self):
        from oasis66_ledger import ledger

        frame = [(1, 0, 1), (74, 0, 1), (78, 0, 1), (79, 0, 4096), (11, 4096, 1)]
        start = [(1, 0x8001, 0)]
        paid = [(2, 0x8004, 0), (87, 0, 1)]
        release = [(85, 0, 1), (86, 0, 0)]

        def sample(boundary):
            events = (
                start
                + [(1, 1, 0), (2, 0x8004, 0)]
                + frame
                + boundary
                + start
                + frame
                + paid
            )
            rows = []
            seq = 0
            for i, (k, a, b) in enumerate(events):
                rows.append((i, i, k, 4, a, b, seq, 0))
                seq += k == 1 and a == 0
            return rows

        stop = [(1, 0x8002, 0)]
        rows = sample(stop + release)
        with self.assertRaises(ValueError):
            ledger(rows)
        self.assertEqual(ledger(rows, rejoin=True)["discarded_after_stop"], 1)
        for boundary in ([], stop, release, stop + release[:1], release + stop):
            with self.assertRaises(ValueError):
                ledger(sample(boundary), rejoin=True)

    def test_gap_intersection_excludes_tail(self):
        from oasis69_overlap import analyze

        rows = [
            (t, 0, k, c, a, b, 0, 0)
            for t, k, c, a, b in [
                (1, 95, 3, 1, 7),
                (2, 68, 3, 1, 1),
                (4, 1, 4, 0, 0),
                (6, 95, 3, 2, 7),
                (9, 68, 3, 1, 1),
            ]
        ]
        self.assertEqual(analyze(rows, [(3, 8)])["worker_inside_gap_ms"], 3e-6)

    def test_worker_boundaries(self):
        rows = [(0, 0, 1, 3), (2, 0, 76, 1), (3, 0, 70, 3), (6, 0, 70, 3)]
        r = overlap(rows, [(2, 3), (4, 5)])
        self.assertEqual(
            (r["markers_inside"], r["next_video70"], r["usb_returns_inside"]), (1, 2, 1)
        )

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
