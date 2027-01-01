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

    def test_aa_never_joins_across_errors_or_parked_phone(self):
        from oasis92_visit import projection
        start = b'AA90 attach\nR14 phone version reply\nAA90 tls\nAA90 request\nAA90 auth\n'
        end = b'AA90 resume\nAA90 frame\nAA90 goodbye\n'
        for gap in (b'AA90 incomplete',b'AA90 read',b'AA90 receive',b'AA90 output',b'phone92 parked',
                    b'phone92 unavailable',b'R15 verified APP',b'AA90 ready | SW',
                    *(b'AA90 end-'+bytes([letter]) for letter in b'123456789ABCD')):
            with self.subTest(gap=gap):
                mixed = start + gap + b'\n' + end
                result = projection(mixed + start + end)
                self.assertEqual(result['wait_sequences'],2)
                self.assertEqual(result['sequences_without_frame'],1)
                self.assertEqual(result['first_frame_sessions'],1)
                self.assertEqual(result['ordered_counts']['reply_after_frame'],1)
                self.assertIsNone(result['phone_attempts'])
                self.assertIsNone(result['normal_usb_return'])
        preempt = start + b'AA90 resume\nAA90 yield\n'
        self.assertEqual(projection(preempt + b'AA90 frame\n')['first_frame_sessions'],0)
        self.assertEqual(projection(preempt + end)['first_frame_sessions'],1)
        self.assertFalse(projection(start + end + b'AA90 end-C\nAA90 end-2\n')['fault_markers'])
        self.assertFalse(projection(start.replace(b'reply',b'reply-failed')+end)['first_frame_sessions'])

    def test_aa_good_frame_followed_by_guidance_stop(self):
        stream = (b'AA90 attach\nR14 phone version reply\nAA90 tls\nAA90 request\n'
                  b'AA90 auth\nAA90 resume\nAA90 frame\nAA90 end-D\nAA90 goodbye\n'
                  b'AA90 attach\nAA90 private_word\nAA90 incomplete\n')
        for side in ('A','B'):
            base = self.root/'AA'/side
            base.mkdir(parents=True)
            (base/'status.log').write_bytes(stream)
        result = self.read()
        aa = result['inputs']['AA']
        self.assertEqual(aa['fault_markers'],{'end-D':1,'incomplete':1})
        self.assertEqual(aa['first_frame_sessions'],1)
        self.assertNotIn('reply_after_frame',aa['ordered_counts'])
        self.assertIn('AA:interrupted_trace',result['issues'])
        self.assertIn('AA:wait_without_frame',result['issues'])
        self.assertNotIn('AA:no_ordered_frame_evidence',result['issues'])
        self.assertIn('end-D 1',brief(result))
        self.assertNotIn('private_word',str(result))

    def test_both_marker_reads_can_veto_even_if_one_looks_complete(self):
        k='install-pre'
        self.phase(k,baseline()['stock_app'])
        logs=[self.root/k/p/'gate0_probe.log' for p in ('A','B')]
        good=logs[0].read_bytes()
        stop=b'OASIS43 gate0_probe NEW\r\nBEGIN gate0_probe tick=1\r\nFAIL install.a_present tick=2\r\n'
        for a,b in ((good,stop),(stop,good),(stop,b'bad'),(stop,stop.replace(b'present',b'unknown')),(stop,stop)):
            logs[0].write_bytes(a)
            logs[1].write_bytes(b)
            result=self.read()
            item=result['inputs'][k]
            self.assertNotIn('verified',item)
            self.assertIn('설치 표식',brief(result))
            self.assertEqual('invalid_or_different_copies' in item['blockers'],a!=b)
            self.assertIn('install_marker_present_or_unknown',item['blockers'])
            self.assertEqual(result['installation'],'HOLD')
            self.assertFalse(result['r15_space']['steps'])

    def test_up_body_is_never_independent_recovery(self):
        from gates47_results import MANAGER
        for stage,app,expected in (('install-post',side93(),'r15'),
                                   ('return-post',baseline()['stock_app'],'stock')):
            current=app.copy()
            current['/application/ucomh_new.up']=current.pop(MANAGER)
            self.phase(stage,current)
            result=self.read()
            item=result['inputs'][stage]
            self.assertNotIn('verified',item)
            self.assertIn('manager_backup_entry_present',item['blockers'])
            h=item['interruption']
            self.assertEqual(h['manager_backup_body'],expected)
            self.assertEqual(h['manager'],'absent')
            self.assertFalse(h['independent_recovery_proven'])
            self.assertFalse(h['safe_to_retry'])
            self.assertIn('독립 복구 미확인',brief(result))
            (self.root/stage/'B'/'extra').write_bytes(b'no')
            self.assertNotIn('interruption',self.read()['inputs'][stage])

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
