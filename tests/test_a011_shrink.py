from unittest import TestCase
from check_a011_shrink import load,compatible,control,options,tree,TARGET,screen,start


class Allocation(TestCase):
    def test_all_four_transitions_reconstructed(self):
        data=load()
        self.assertEqual(control(data),[18,12,18,12])
        self.assertIsNone(start(data,1,{TARGET:[(1508,2)]}))
        for n in (True,1684,152768,100000.0):
            with self.assertRaises(ValueError):screen(data,n)

    def test_both_observed_suffixes_and_exact_counts(self):
        limits={TARGET:2}
        self.assertTrue(compatible(1,TARGET,[(4,119217),(200000,33550)],limits))
        self.assertFalse(compatible(1,TARGET,[(4,119218),(200000,33549)],limits))
        self.assertFalse(compatible(3,TARGET,[(4,119216),(200000,33550)],limits))
        self.assertFalse(compatible(3,TARGET,[(4,10),(100,10),(400,152747)],limits))
        self.assertFalse(compatible(0,TARGET,[(4,1684),(200000,33550)],limits))
        self.assertTrue(compatible(2,TARGET,[(4,1685),(200000,33550)],limits))

    def test_pruning_preserves_file_order(self):
        free=([(3,10),(13,20)],3,{})
        paths=tree([('a','b'),('b','a')])
        outcomes=list(options(free,paths,{'a':6,'b':7},{'a':1,'b':1},1))
        self.assertEqual(outcomes,[{'b':[(3,7)],'a':[(13,6)]}])
