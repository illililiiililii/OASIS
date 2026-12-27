"""Synthetic Gate framing. No removable media is read or written."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from test_oasis86_visit import fixture
from oasis86_recovery import LOG
from oasis86_visit import inventory_snapshot
from oasis88_field import reference,visit88,edition_for
from gates45_check import baseline


class TestProfiles(unittest.TestCase):
    def check(self,raw,edition=None,phase='install-post'):
        with TemporaryDirectory() as d:
            for name in ('A','B'):
                folder=Path(d)/name
                folder.mkdir()
                (folder/LOG).write_bytes(raw)
            return inventory_snapshot(Path(d),phase,edition=edition)[0]

    def test_history(self):
        legacy=fixture('install-post')
        for edition in ('base','enhanced'):
            with self.subTest(edition=edition):
                job=visit88(edition,'carA')
                self.assertEqual(edition_for(job),edition)
                self.assertNotIn('verified',self.check(legacy,edition))
                self.assertNotIn('blockers',self.check(fixture('return-post'),edition,'return-post'))
                profile=reference(edition)
                stock=baseline()
                with patch('test_oasis86_visit.baseline',return_value=dict(stock,a009_app=profile)):
                    raw=fixture('install-post')
                for phase in ('install-post','return-pre'):
                    report=self.check(raw,edition,phase)
                    self.assertNotIn('blockers',report)
                    self.assertEqual(report['verified']['inventory'],'a010_'+edition)
                    self.assertEqual(report['verified']['files'],125)
                    self.assertEqual(report['installation'],'HOLD')
                for other in (None,'base' if edition=='enhanced' else 'enhanced'):
                    self.assertNotIn('verified',self.check(raw,other))
                self.assertNotIn('verified',self.check(raw,edition,'return-post'))
                changed=raw.replace(profile['/application/navi/i30lc50.dll']['sha256'].encode(),b'0'*64)
                self.assertNotIn('verified',self.check(changed,edition))
                scarce=raw.replace(b'67108864',b'35000000')
                self.assertIn('a010_transient_headroom',self.check(scarce,edition)['blockers'])

    def test_invalid_profile(self):
        for name in ('','auto','A009','Base'):
            self.assertRaises(ValueError,reference,name)
        self.assertRaises(ValueError,visit88,'base','../../escape')
        self.assertRaises(ValueError,edition_for,Path('A010-enhanced-carA'))
        with patch('oasis88_field.PROFILE_HASH','0'*64):
            self.assertRaises(ValueError,reference,'enhanced')

    def test_local_limits_are_pinned_to_the_edition(self):
        from oasis88_field import pc_limits
        a=pc_limits('base')
        b=pc_limits('enhanced')
        self.assertEqual(a.count('끊김 0곳'),2)
        self.assertIn('끊김 16곳',b)
        self.assertIn('끊김 26곳',b)
        for report in (a,b):
            self.assertIn('21건',report)
            self.assertIn('장착 보류',report)
        self.assertRaises(ValueError,pc_limits,'auto')
        with patch('oasis88_field.CYCLE_HASH','0'*64):
            self.assertRaises(ValueError,pc_limits,'base')
