import unittest
from oasis80_intervals import intervals


class Intervals(unittest.TestCase):
    def trace(self, events):
        return intervals([(ms*10**6,0,k,ch,a,b,0,0) for ms,k,ch,a,b in events])

    def test_admission_and_completed_send(self):
        data=self.trace([(0,1,3,0x8001,0),(1,1,4,0x8001,0),(2,95,3,1,43),
                         (5,68,3,5,10),(18,68,3,5,5),(21,1,3,0,3),
                         (42,2,3,0x8004,0),(50,1,4,0,12),(56,2,4,0x8004,0),
                         (1052,95,3,2,23),(1054,68,3,5,5)])
        g=data['groups']['new_music']
        self.assertEqual([g[k] for k in ('before_tls','within_tls','after_tls','after_send',
                                         'post_send_music','long_clean','mostly_after')],
                         [3,13,1034,1010,1,1,1])

    def test_overlap_is_clipped_not_negative(self):
        g=self.trace([(0,95,3,1,41),(3,68,3,5,10),(7,95,3,2,22),
                      (12,68,3,5,5),(15,68,3,5,5)])['groups']['continuation_no_data']
        self.assertEqual((g['before_tls'],g['within_tls'],g['after_tls'],g['overlapped']),(3,4,0,1))
        self.assertIsNone(g['after_send'])

    def test_failure_not_counted_as_clean(self):
        g=self.trace([(0,95,3,1,41),(1,68,3,10,10),(500,77,1,0,0),
                      (1200,95,3,2,22),(1300,68,3,5,5)])['groups']['continuation_no_data']
        self.assertEqual(g['over_1s'],1)
        self.assertNotIn('long_clean',g)

    def test_ambiguous_acks_and_unfinished_records(self):
        events=[(0,1,3,0x8001,0),(1,95,3,1,43),(2,68,3,10,10),(3,1,3,1,0),
                (4,1,3,0,0),(5,2,3,0x8004,0),(6,2,3,0x8004,0),(9,95,3,2,23)]
        with self.assertRaises(ValueError):
            self.trace(events)
        g=self.trace(events+[(13,68,3,5,5)])['groups']['new_no_data']
        self.assertEqual(g['since_last_local'],3)
        self.assertIsNone(g['after_send'])
