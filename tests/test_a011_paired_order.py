"""Small allocation counterexamples only, no CE files or drive access."""
from unittest import TestCase
from check_a011_paired_order import simulate,MANAGER


class Paired(TestCase):
    def test_no_reuse_before_return(self):
        order=['a','b']
        pool={7,8,9}
        trial=simulate(order,pool,7,{'a':[9],'b':[7,8]},{'a':2,'b':1})
        self.assertIsNone(trial(order))
        self.assertEqual(trial(['b','a']),{'b':[(7,1)],'a':[(8,2)]})

    def test_no_worse_chain(self):
        order=['a','b']
        pool={7,10,11}
        sizes={'a':2,'b':1}
        trial=simulate(order,pool,7,{},sizes)
        self.assertEqual(trial(order),{'a':[(7,1),(10,1)],'b':[(11,1)]})
        strict=simulate(order,pool,7,{},sizes,{'a':[(10,2)],'b':[(7,1)]})
        self.assertIsNone(strict(order))
        self.assertEqual(strict(['b','a']),{'b':[(7,1)],'a':[(10,2)]})

    def test_conflicting_ownership_missing_capacity_and_live_updater(self):
        with self.assertRaises(AssertionError):
            simulate(['a','b'],{7,8},7,{'a':[7],'b':[7]},{'a':1,'b':1})
        with self.assertRaises(AssertionError):
            simulate(['a'],{7},7,{}, {'a':2})
        with self.assertRaises(AssertionError):
            simulate([MANAGER],{7},7,{MANAGER:[7]},{MANAGER:1})
