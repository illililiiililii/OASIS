"""Fail closed before changing the isolated APP model."""
import unittest
from check_oasis94_roundtrip import admission,OWN,TARGET
from oasis92_inventory import side94,baseline


class Precondition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stock=baseline()['stock_app']
        cls.target=side94()

    def test_two_exact_inputs(self):
        admission(self.stock,self.stock,self.target,False)
        admission(self.target,self.stock,self.target,True)

    def test_foreign_or_incomplete(self):
        for restore,expected in ((True,self.target),(False,self.stock)):
            for path in OWN|{TARGET}:
                modified=expected.copy()
                modified[path]=None
                with self.assertRaises(ValueError):
                    admission(modified,self.stock,self.target,restore)
            with self.assertRaises(ValueError):
                admission(expected,self.stock,self.target,not restore)

    def test_changed_original_or_additional_deletion(self):
        for extra in ({TARGET:None},{'/unknown':None}):
            with self.assertRaises(ValueError):
                admission(self.stock,self.stock,self.target|extra,False)
