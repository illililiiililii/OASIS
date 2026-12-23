import unittest

from oasis65_replay import schedule
from oasis65_overlap import measure, credits65


class Replay65(unittest.TestCase):
    def test_cases(self):
        for source in ('tab64f', 'tab64g', 'back65', 'idle65'):
            actions = schedule(False, source)
            self.assertTrue(all(a[0]<b[0] for a,b in zip(actions,actions[1:])))
            self.assertEqual(actions[-1][1], 'end')
            self.assertEqual(sum(op=='rear' for _,op in actions), {'back65':2,'idle65':3}.get(source,1))
            self.assertEqual(sum(op=='rear' for _,op in actions),
                             sum(op=='clear' for _,op in actions))
            self.assertIn('tap 580 103', [op for _,op in schedule(True)])
        self.assertIn((46583581,'tap 720 436'),schedule())

    def test_stop_after_lagging_credits(self):
        rows=[]
        def mark(kind,code,seq=0):
            rows.append((len(rows),0,kind,4,code,0,seq,0))
        mark(1,0x8001)
        mark(1,1)
        mark(2,0x8004)
        for i in range(4):
            mark(1,0,i)
            mark(74,i,i+1)
            mark(11,4096,i+1)
        mark(2,0x8004,4)
        mark(1,0x8002,4)
        result=credits65(rows)
        self.assertEqual(result["unpaired"],[(2,1),(3,2),(4,3)])
        self.assertTrue(result["stop"])
        self.assertEqual(result["peak"],4)
        for i in (0,1,2,3,4,5,13):
            with self.assertRaises(ValueError):
                credits65(rows[:i]+rows[i+1:])
        mark(2,0x8004,4)
        with self.assertRaises(ValueError):
            credits65(rows)

    def test_overlap(self):
        rows=[]
        def mark(kind,ch=4,arg=0,size=0):
            i=len(rows)+1
            rows.append((i*1000000,i*32,kind,ch,arg,size,(i+9)//11,0))
        mark(2,4,0x8004)
        for _ in range(2):
            mark(1)
            mark(64,1)
            mark(74)
            mark(78)
            mark(68)
            mark(68)
            mark(69)
            mark(79,4,0,4096)
            mark(65,1)
            mark(11,4,4096)
            mark(2,4,0x8004)
        mark(80)
        mark(81,1)
        mark(81,2)
        result=measure(rows)
        self.assertEqual(result['worker_tls'],2)
        self.assertEqual(result['worker_in'],2)
        self.assertEqual(result['worker_video_tls'],0)
        self.assertEqual(result['worker_backend_returns'],0)
        for i in (0,2,3,4,8,9,10,11,-1,-3):
            with self.assertRaises(ValueError, msg=str(i)):
                measure([v for j,v in enumerate(rows) if j!=i%len(rows)])
