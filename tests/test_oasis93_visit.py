"""Drive-free post-install and incomplete return scenarios."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from oasis92_inventory import enhanced,side93,baseline
from oasis92_visit import PHASE,review,brief
from test_oasis86_visit import fixture


class Return(unittest.TestCase):
    edition='a011-r15-enhanced'

    def setUp(self):
        store=TemporaryDirectory()
        self.addCleanup(store.cleanup)
        self.root=Path(store.name)

    def phase(self, name, app, hour=1):
        with patch('test_oasis86_visit.baseline',return_value={PHASE[name]:app}):
            raw=fixture(name).replace(b'hour=1 ',('hour=%d ' % hour).encode())
        for k in ('A','B'):
            dest=self.root/name/k
            dest.mkdir(parents=True,exist_ok=True)
            (dest/'gate0_probe.log').write_bytes(raw)

    def read(self):
        return review(self.root,edition=self.edition)

    def test_history_and_old_release(self):
        stock=baseline()['stock_app']
        for hour,name in enumerate(PHASE,1):
            self.phase(name,stock if PHASE[name]=='stock_app' else side93(),hour)
        current=self.read()
        self.assertEqual([current['inputs'][k]['verified']['files'] for k in PHASE],[119,126,126,119])
        self.assertEqual(current['inputs']['chain']['inventory_history'],list(PHASE))
        self.assertIn('R15',brief(current))
        self.assertEqual(current['installation'],'HOLD')
        self.assertIsNone(current['rb_placement'])
        self.assertNotIn('verified',review(self.root)['inputs']['install-post'])

    def test_lost_manager_and_unrecognized_data(self):
        from gates47_results import MANAGER,RB
        modified=side93()
        del modified[MANAGER]
        modified['/application/extraneous.user']=modified[RB]
        self.phase('return-pre',modified)
        target=self.read()
        d=target['inputs']['return-pre']['interruption']
        self.assertEqual(d['manager'],'absent')
        self.assertFalse(d['manager_body_known'])
        self.assertEqual(d['extra_count'],1)
        self.assertIsNone(d['bootable'])
        self.assertNotIn('extraneous',str(d))
        self.assertFalse(d['safe_to_retry'])
        self.assertIn('자동 재시도 금지',brief(target))

    def test_capacity_seventh_deletion_and_same_total(self):
        from oasis92_visit import r15_space
        def sample(n):
            return dict(verified={'files':126},gate={'volumes':{'DiskA':dict(
                block=512,total=262144000,available=n,free=n)}})
        need=(65536+356900-319746)*512
        stages={'return-pre':sample(need)}
        self.assertFalse(r15_space(stages)['issues'])
        stages['return-pre']=sample(need-512)
        stages['return-post']=sample(need-512-(322419-319746)*512)
        risk=r15_space(stages)
        self.assertEqual(risk['issues'],['return-pre:r15_side_release_space_risk'])
        self.assertEqual(risk['steps']['return-pre']['side_not_released_bytes'],-512)
        self.assertGreater(risk['steps']['return-pre']['after_floor_bytes'],0)
        self.assertIsNone(risk['release_confirmed'])
        stages['return-post']=sample(need-512)
        self.assertIn('return:r15_space_delta_review',r15_space(stages)['issues'])
        for v in (need+1,-512,True):
            stages['return-pre']=sample(v)
            self.assertNotIn('return-pre',r15_space(stages)['steps'])
        self.assertFalse(r15_space({})['safe_to_retry'])

    def test_incomplete_return(self):
        stock=baseline()['stock_app']
        test=side93()
        side='/application/navi/oasisav.gcf'
        self.assertEqual(test['/application/av/rbmedia_lit.gcf'],stock['/application/av/rbmedia_lit.gcf'])
        self.phase('return-post',stock|{side:test[side]})
        self.phase('return-pre',enhanced())
        self.phase('install-post',{p:v for p,v in test.items() if p!=side})
        self.phase('install-pre',test)
        data=self.read()
        for phase in PHASE:
            self.assertNotIn('verified',data['inputs'][phase])
            self.assertIn('incomplete_or_wrong_phase_inventory',data['inputs'][phase]['blockers'])
        delta=data['inputs']['return-post']['interruption']
        self.assertEqual((delta['manager'],delta['side'],delta['stock_edits']),('stock','r15',11))
        self.assertEqual(delta['additions'],1)
        self.assertIsNone(data['restored_space_delta_bytes'])
        with self.assertRaises(ValueError):
            review(self.root,edition='auto')
