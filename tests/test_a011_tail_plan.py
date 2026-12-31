"""No CE or disk modification. Never count a short prefix as completion."""
import unittest
from check_a011_tail_plan import MANAGERS,groups,plan,verify


class TailPlan(unittest.TestCase):
    def test_preceding_layout_controls_both_fat_copies(self):
        for side,head,n,spans in (('install',1509,967,9),('restore',323923,969,9),
                                   ('install',242317,967,8)):
            rows=plan(side,head,1508)
            self.assertEqual(len(rows),3+2*spans)
            self.assertEqual(rows[2]['sector'],334707)
            for copy in (0,1):
                sectors=rows[3+copy::2]
                self.assertEqual([r['copy'] for r in sectors],[copy]*spans)
                self.assertEqual([k for r in sectors for k in range(r['first'],r['last']+1)],
                                 list(range(head,head+n)))
                self.assertTrue(all(r['first']//128==r['last']//128 for r in sectors))
        for head,n in ((0,967),(242317,966),(512000,969)):
            with self.assertRaises(ValueError):list(groups(head,n))

    def test_reordered_or_shortened_trace_is_not_a_new_layout(self):
        for head in (1509,242317):
            rows=[dict(r,cmd=11+i) for i,r in enumerate(plan('install',head,1508))]
            data=dict(marker_cluster=1508,deleted=10,steps=rows,same_chain_as_old_exe=True,
                      backup_sha256=MANAGERS['install'][1],manager_sha256=MANAGERS['restore'][1],
                      backup_clusters=967)
            self.assertEqual(verify('install',head,1508,data),len(rows))
            for wrong in (rows[:-2],rows[:-1],rows+[rows[-1]],rows[:3]+rows[4:]+rows[3:4],
                          rows[:-1]+[dict(rows[-1],sector=99)]):
                with self.assertRaises(ValueError):verify('install',head,1508,dict(data,steps=wrong))
            with self.assertRaises(ValueError):verify('install',head+1,1508,data)
            with self.assertRaises(ValueError):verify('install',head,1509,data)
            with self.assertRaises(ValueError):verify('install',head,1508,dict(data,backup_sha256='0'*64))
