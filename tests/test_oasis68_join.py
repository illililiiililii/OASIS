import unittest

from oasis68_join import join


class Join(unittest.TestCase):
    def setUp(self):
        self.rows = [
            (n * 1000000, 0, *row)
            for n, row in enumerate(
                [
                    (95, 3, 1, 41),
                    (68, 3, 5, 10),
                    (68, 3, 5, 5),
                    (78, 4, 0, 0),
                    (92, 3, 0, 0),
                    (1, 4, 0, 1),
                    (79, 4, 0, 0),
                    (93, 3, 0, 0),
                    (75, 1, 0, 0),
                    (95, 3, 2, 42),
                    (76, 1, 0, 14),
                    (68, 3, 10, 10),
                ]
            )
        ]

    def test_concurrent(self):
        r = join(self.rows)
        self.assertEqual(
            (r["resume"], r["host_gap_ms"], r["music"]), ("continuation", 9, 1)
        )
        self.assertEqual(r["next_host_to_tls_ms"], 2)
        self.assertEqual(r["session_overlap_ms"], 2)
        self.assertEqual(r["gap_ms"], {"aac": 3, "dsp": 3, "read": 1})

    def test_reject_missing_rows(self):
        for i in range(len(self.rows)):
            if i in (5,):
                continue
            with self.subTest(i=i), self.assertRaises((ValueError, KeyError)):
                join(self.rows[:i] + self.rows[i + 1 :])

    def test_stop_order(self):
        for i, sign in [(9, -1), (10, 1)]:
            rows = self.rows.copy()
            rows.insert(i, (rows[i][0] - 500000, 0, 1, 4, 0x8002, 2))
            self.assertEqual(join(rows)["stop_minus_header_ms"], 0.5 * sign)
        self.assertIsNone(join(self.rows)["stop_minus_header_ms"])

    def test_excludes_idle(self):
        extended = self.rows + [
            (100000000, 0, 95, 3, 3, 43),
            (110000000, 0, 68, 3, 10, 10),
        ]
        self.assertEqual(join(extended)["resume_header"], 3)
        self.assertEqual(join(extended, music_only=True)["resume_header"], 2)
        self.assertIsNone(join(extended[:5] + extended[6:], music_only=True))

    def test_coalesced(self):
        rows = self.rows.copy()
        header = rows.pop(9)
        rows.insert(1, (0, *header[1:]))
        self.assertEqual(join(rows)["host_gap_ms"], 0)
