import unittest
from oasis78_budget import budget


class Costs(unittest.TestCase):
    def test_disjoint_cost(self):
        data=[(0,0,66,1),(1,1,75,1),(2,2,78,4),(4,4,79,4),(5,5,76,1),
              (6,6,67,1),(10,10,95,3)]
        costs=budget(data)
        self.assertEqual(costs['host_pct'],dict(guest_in_wait=20,host_read=20,lc_decode=20,other=40))
        self.assertEqual(costs['guest_pct'],costs['host_pct'])

    def test_crossed_in(self):
        with self.assertRaisesRegex(ValueError,'different USB IN'):
            budget([(0,0,75,1,0,0,0,100),(1,1,76,1,0,0,0,102),(2,2,95,3)])

    def test_gap_edges(self):
        for pair in ((75,75),(76,75),(75,77),(75,95),(66,67)):
            a,b=pair
            with self.assertRaises(ValueError):
                budget([(0,0,a,1),(1,1,b,2 if b==67 else 1),(2,2,95,3)])
        with self.assertRaises(ValueError):budget([(2,2,95,3),(3,1,95,3)])
        self.assertEqual(budget([(1,1,75,1),(2,2,95,3)],last_open_read=True)['ticks'],1)
