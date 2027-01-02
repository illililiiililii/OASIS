"""R17 must not accept a retained R16 menu or ignore a partial restore."""
import unittest
from oasis92_inventory import side95, side94, baseline
from oasis92_visit import PHASE, review, brief, r15_space
import test_oasis93_visit as prior
from check_a011_cold_settle import expected_inputs
from check_oasis95_stage import RUN
from check_oasis93_stage import RUN as FIRST


class Visit(unittest.TestCase):
    edition='a011-r17-enhanced'
    setUp=prior.Return.setUp
    phase=prior.Return.phase
    read=prior.Return.read

    def test_no_version_alias(self):
        self.assertEqual([k for k,v in side95().items() if side94()[k]!=v],
                         ['/application/navi/gddnavi.exe'])
        for hour,name in enumerate(PHASE,1):
            self.phase(name,baseline()['stock_app'] if PHASE[name]=='stock_app' else side95(),hour)
        current=self.read()
        self.assertEqual([current['inputs'][k]['verified']['files'] for k in PHASE],[119,126,126,119])
        self.assertIn('A011-R17',brief(current))
        self.assertIn('r17_space',current)
        self.assertEqual(current['installation'],'HOLD')
        self.assertIsNone(current['rb_placement'])
        older=review(self.root,edition='a011-r16-enhanced')
        self.assertNotIn('verified',older['inputs']['install-post'])

    def test_old_navigation_is_a_mixed_volume(self):
        self.phase('return-pre',side94())
        row=self.read()['inputs']['return-pre']
        self.assertNotIn('verified',row)
        audit=row['interruption']
        self.assertEqual((audit['unknown_edits'],audit['r17_edits'],audit['additions']),(1,10,7))
        self.assertIsNone(audit['bootable'])
        self.assertFalse(audit['safe_to_retry'])

    def test_registry_only_trial_never_matches_r17(self):
        draft=side95()
        draft['/application/navi/gddnavi.exe']=dict(bytes=6206976,
            sha256='eb84c33d359669d23978744d44867bb132f1f8b9701d41253afc467f975ec682')
        self.phase('return-pre',draft)
        self.assertNotIn('verified',self.read()['inputs']['return-pre'])

    def test_capacity(self):
        def sample(n):
            return dict(verified={'files':126},gate={'volumes':{'DiskA':dict(
                block=512,total=262144000,available=n,free=n)}})
        need=(65536+356900-319749)*512
        for n in (need-512,need):
            model=r15_space({'return-pre':sample(n)},version='r17')
            self.assertEqual(model['steps']['return-pre']['side_not_released_bytes'],n-need)
            self.assertFalse(model['safe_to_retry'])
            self.assertEqual(bool(model['issues']),n<need)

    def test_distinct_journal_counts(self):
        for path,counts in ((RUN,[3,6]),(FIRST.with_name('A011-R15-enhanced-cycle2'),[9,12]),
                            (RUN.with_name('A011-R17-enhanced-cycle2'),[9,12])):
            self.assertEqual([expected_inputs(path,k) for k in ('candidate','rollback')],counts)
        for bad in ['base-cycle1','base-cycle2','enhanced-cycle3']:
            with self.assertRaises(ValueError):
                expected_inputs(RUN.with_name('A011-R17-'+bad),'candidate')
