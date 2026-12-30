"""Synthetic metadata mutations only. Never create or promote a CE observation."""
from copy import deepcopy
import json
from unittest import TestCase

from check102_return import DOC,KEY,compare


class Comparison(TestCase):
    def setUp(self):
        self.old=json.loads((DOC/'rear96Matched96A010UndoEnhanced26.json').read_bytes())
        path=DOC/'rear101-restore-cold.json'
        layout=json.loads(path.read_bytes())['restore-cold']['media']['runs']
        self.mock=dict(deepcopy(self.old),key=KEY,profile='rollback102',runs=layout)

    def test_first_eight_failure_kept(self):
        result=compare(self.old,self.mock)
        self.assertTrue(result['comparable'])
        self.assertEqual(result['full_delta_ticks'],0)
        self.assertTrue(all(s.startswith('FAIL') for s in result['first8']))

    def test_reject_changed_evidence(self):
        for field in ('warning','guide','keys','count_match'):
            with self.assertRaises(AssertionError):
                compare(self.old,dict(self.mock,full=dict(self.mock['full'],**{field:0})))
        with self.assertRaises(AssertionError):
            compare(self.old,dict(self.mock,inputs=self.mock['inputs'][:-1]))
        with self.assertRaises(AssertionError):
            compare(self.old,dict(self.mock,record674=dict(self.mock['record674'],sha256='other')))

    def test_no_time_claim_for_mismatch_or_missing_frame(self):
        for changes in [dict(map_ready=False),dict(screens=dict(self.mock['screens'],map='other')),
                        dict(full=None),dict(full=dict(self.mock['full'],during=False))]:
            self.assertIsNone(compare(self.old,dict(self.mock,**changes))['full_delta_ticks'])
