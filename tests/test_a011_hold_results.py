"""Release, failure and evidence boundaries for the R13 PC-only results."""
from copy import deepcopy
import json
from unittest import TestCase

from check_a011_hold_results import check,NAMES,DOC,review


class Evidence(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reports={n:json.loads((DOC/('a011-r13-'+n+'.json')).read_bytes()) for n in NAMES}

    def test_no_success_substitution(self):
        self.assertEqual(len(check(self.reports)),4)
        changes=[('aa-rear2227-rejected','passed',True),('cycle2-menu-rejected','accepted',True),
                 ('cycle2-user-restore','receipt',self.reports['user-restore']['receipt']),
                 ('cycle2-restore-sectors','cold_verified',True),('install-completion','members',119),
                 ('user-install','map_partition_sha256','changed'),('earlier-enhanced','partial',[]),
                 ('signal','speaker_verified',True),('inventory','release',True),
                 ('2226-clock','prior_rejected',False)]
        for name,key,value in changes:
            with self.subTest(name=name,key=key):
                reports=deepcopy(self.reports)
                reports[name][key]=value
                with self.assertRaises((ValueError,AssertionError)):check(reports)

    def test_omitted_and_unrelated(self):
        with self.assertRaises(ValueError):check(dict(self.reports,extra={}))
        for key in NAMES:
            with self.assertRaises(ValueError):check({k:v for k,v in self.reports.items() if k!=key})

    def test_original_local_pixels_and_receipts(self):
        self.assertEqual(review(),json.loads((DOC/'a011-r13-hold-subset.json').read_bytes()))
