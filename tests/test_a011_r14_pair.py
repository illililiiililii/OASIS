"""Only the exact R13 to R14 pair can enter a local rehearsal."""
import copy
import unittest

from check_a011_pair import R13,R14,PROFILES,RADIO,check_delta
from check_a011_readback import record
from check_a011_r14 import DRIVER,PIN
from check_a011_r14_warning import DISPATCH_PIN,PIN as REJECTED
from oasis_a011_release import expected_total,expected_chains


class Pair(unittest.TestCase):
    def test_reject_unreviewed_input(self):
        for profile in PROFILES:
            old=record(profile,R13)
            change={DRIVER:PIN}
            if profile=='enhanced':change[RADIO]=DISPATCH_PIN
            current=copy.deepcopy(old)
            current['files'].update(change)
            check_delta(R14,profile,old,current,set(change))
            for name,digest in [(DRIVER,old['files'][DRIVER]),(RADIO,REJECTED),(RADIO,DISPATCH_PIN if profile=='base' else '0'*64)]:
                bad=copy.deepcopy(current)
                bad['files'][name]=digest
                with self.assertRaises(AssertionError):check_delta(R14,profile,old,bad,set(change))
            with self.assertRaises(AssertionError):check_delta(R14,profile,old,current,set(change)|{'unlisted'})
            current['stages']['conditional_restore']['margin']+=1
            with self.assertRaises(AssertionError):check_delta(R14,profile,old,current,set(change))

    def test_same_release_and_no_future_grant(self):
        self.assertEqual(expected_total(R14),5724)
        self.assertEqual(expected_chains(R14),expected_chains(R13))
        with self.assertRaises(ValueError):expected_total('A011-R15')
