from itertools import combinations
import unittest
from check_a011_restore_window import allocate,bounds,END,runs


class RestoreWindow(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual(bounds([(2,4),(9,3)],6),
                         dict(available=7,longest=4,minimum_runs=2,single_start_count=0))
        self.assertEqual(bounds([(2,4),(9,3)],3)['single_start_count'],3)
        for x in ([(2,2),(4,2)],[(2,5),(3,3)],[(2,0)],[(END,1)],[(1,6)],[]):
            with self.assertRaises(ValueError):bounds(x,2)

    def test_next_fit_against_individual_clusters(self):
        for n in range(1,7):
            for keys in combinations(range(2,8),n):
                free=[(a,a+k) for a,k in runs(keys)]
                for cursor in range(2,9):
                    ordered=[k for k in keys if k>=cursor]+[k for k in keys if k<cursor]
                    for size in range(1,n+1):
                        residual,after,parts=allocate(free,cursor,size)
                        self.assertEqual(parts,runs(ordered[:size]))
                        self.assertEqual(after,ordered[size-1]+1)
                        self.assertEqual([k for a,b in residual for k in range(a,b)],sorted(ordered[size:]))
                    with self.assertRaises(ValueError):allocate(free,cursor,n+1)

    def test_noncanonical_free_chains(self):
        for free in ([(2,9),(4,5)],[(3,5),(2,3)],[(4,4)],[(2,3),(3,4)],[(1,4)],[(4,END+1)]):
            with self.assertRaises(ValueError):allocate(free,3,1)

    def test_terminal_wrap(self):
        self.assertEqual(allocate([(2,3),(END-1,END)],END,2),([],END,[(2,1),(END-1,1)]))
        for cursor,size in ((1,1),(END+1,1),(3,0)):
            with self.assertRaises(ValueError):allocate([(2,4)],cursor,size)
