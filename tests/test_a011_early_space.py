import unittest
from check_a011_early_space import compare,R12,R13


class EarlyBudget(unittest.TestCase):
    def setUp(self):
        self.prefix = dict(version=R13,until=115,before=320973,after=315249,
                           returned=5724,directory_clusters=1)

    def check(self,peak=323403,**changes):
        return compare(R13,{**self.prefix,**changes},dict(until=115),320973,peak)

    def test_arithmetic_not_observation(self):
        row=self.check()
        self.assertEqual(row['no_release_margin'],-1449)
        self.assertEqual(row['predicted_margin'],4275)
        self.assertEqual(self.check(323402)['observed_margin'],4276)

    def test_reject_mixed_or_partial_release(self):
        for delta in (dict(version=R12),dict(until=114),dict(before=320972),
                      dict(returned=5723,after=315250),dict(after=315248),
                      dict(directory_clusters=0)):
            with self.subTest(delta=delta),self.assertRaises(ValueError):
                self.check(**delta)

    def test_reject_out_of_budget(self):
        for peak in (320972,323404,327679,323403.0):
            with self.subTest(peak=peak),self.assertRaises(ValueError):
                self.check(peak)
