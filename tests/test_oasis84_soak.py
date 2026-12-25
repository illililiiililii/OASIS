import unittest
from oasis84_soak import series


class Series(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(cycle=i, retired=36, python_threads=1, elapsed=2*i,
                          private=i, rss=5, handles=10, threads=2) for i in range(1, 26)]

    def test_nonoverlapping(self):
        out = series(self.rows, 25, 36)
        self.assertEqual(out["retired"], 900)
        self.assertEqual(out["resources"]["private"]["late"], 20.5)
        self.assertEqual(series(self.rows[:3],3,36)["window"],1)

    def test_no_compensation_across_sessions(self):
        rows=[dict(r,read=48,w1c=48,transfers=2304,distinct_reads=2304,
                   already_pending=0,clear_without_distinct_read=0) for r in self.rows[:2]]
        self.assertEqual(series(rows,2,36,mailbox=True)["irq"]["read"],96)
        for k in ("read","w1c","transfers","distinct_reads","already_pending",
                  "clear_without_distinct_read"):
            with self.subTest(k=k),self.assertRaises(ValueError):
                series([dict(r,**{k:r[k]+i}) for r,i in zip(rows,(-1,1))],2,36,mailbox=True)

    def test_reset_requires_per_session_counts(self):
        rows = [dict(r, read=48, w1c=48, transfers=2304, distinct_reads=2304,
                     already_pending=0, clear_without_distinct_read=0,
                     blocked_resets=216, released84=7) for r in self.rows[:2]]
        with self.assertRaises(ValueError):
            series(rows, 2, 36, reset=True)
        self.assertEqual(series(rows, 2, 36, mailbox=True, reset=True)['irq']['blocked_resets'], 432)
        for field in ('blocked_resets', 'released84'):
            for pair in ((None, 7), (rows[0][field]-1, rows[1][field]+1)):
                with self.subTest(field=field, pair=pair), self.assertRaises(ValueError):
                    series([dict(r, **{field:n}) for r,n in zip(rows, pair)], 2, 36,
                           mailbox=True, reset=True)

    def test_reject(self):
        with self.assertRaises(ValueError):
            series(self.rows[:-1],25,36)
        for k,v in (("cycle",1),("python_threads",2),("retired",35),("elapsed",2),
                    ("elapsed",float("nan")),("handles",None),("private",-1)):
            with self.subTest(k=k),self.assertRaises(ValueError):
                series([self.rows[0],dict(self.rows[1],**{k:v})],2,36)
