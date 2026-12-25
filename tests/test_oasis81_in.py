import unittest
from oasis81_in import partition


def event(t,k,a=0,b=0,n=1,c=1):
    return (t,0,k,c,a,b,0,n)


class TestIn(unittest.TestCase):
    def test_clipped_overlap(self):
        rows=[event(1,64,512),event(2,75),event(3,95,c=3),event(5,76,b=512),
              event(6,78,c=4),event(9,65,512,512),event(10,64,512,4),
              event(11,79,c=4),event(12,75,n=2),event(13,76,b=4,n=2),
              event(15,95,c=3),event(16,65,4,512)]
        got=partition(rows,2,10)
        self.assertEqual(got['ns'],dict(backend=3,prefetched=4,between=1,submit=2,bridge=2))
        self.assertEqual(sum(got['lc_wall_ns'].values()),5)
        self.assertEqual(got['counts']['bytes'],512)
        for bad in (event(5,76,n=2),event(5,77),event(2,76),event(5,79,c=4),event(5,64,512)):
            with self.assertRaises(ValueError):
                partition(rows[:3]+[bad]+rows[4:],2,10)
