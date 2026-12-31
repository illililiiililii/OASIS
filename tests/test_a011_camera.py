"""No CE startup. Reject incomplete cycles and foreign camera scenarios."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import check_a011_camera as r1
from check89_live import chain,run
from check89_sync import contact
from check94_camera import STEPS


class CameraInputs(unittest.TestCase):
    def test_cold_receipt_required(self):
        with TemporaryDirectory() as tmp,patch.object(r1,'HOME',Path(tmp)), \
                patch.object(r1,'check',side_effect=AssertionError('read too early')):
            for key,(name,mode,when,panel) in r1.A011_MATCH.items():
                with self.subTest(name=name):
                    self.assertEqual(contact(key),STEPS[0][1])
                    self.assertEqual((mode,when,panel),('original','26','path'))
                    with self.assertRaisesRegex(ValueError,'cold phase'):
                        chain(name)

    def test_crossed_profile_and_changed_timing(self):
        for key,(name,mode,when,panel) in r1.A011_MATCH.items():
            tag='compare89sync'+key
            for args in ((name,mode,'20','trace',tag,panel),
                         (name,'media95',when,'trace',tag,panel),
                         (name,mode,when,'trace',tag+'Other',panel),
                         (name,mode,when,'fast',tag,panel),
                         (name,mode,when,'trace',tag,'none')):
                with self.assertRaisesRegex(ValueError,'only matched'):
                    run(*args,replay=True)

    def test_variant_and_revision_controls(self):
        import json
        from check96_acquisition import DOC
        expected={f'MatchedA011R{rev}{profile}{suffix}26'
                  for rev in range(1,10) for profile in ('Base','Enhanced') for suffix in ('','Undo')}
        self.assertEqual(set(r1.A011_MATCH),expected)
        for key,(name,*_) in r1.A011_MATCH.items():
            with self.subTest(key=key):
                self.assertEqual(r1.revision(name),'A011-'+key[len('MatchedA011'):][:2])
                tag='Stock' if 'Undo' in key else 'A010Enhanced' if 'Enhanced' in key else 'A010Base'
                path=DOC/('rear96Matched96'+tag+'26.json')
                row=json.loads(path.read_bytes())
                row['profile']=name
                self.assertEqual(r1.control(key,row,DOC)['key'],row['key'])
                for bad in (dict(dispatcher='0'*64),dict(inputs=[]),dict(profile=name+'-other')):
                    with self.assertRaises(AssertionError):
                        r1.control(key,dict(row,**bad),DOC)

    def test_mismatched_media_bytes(self):
        with patch.object(r1,'read',return_value=()), \
                patch.object(r1,'app_files',return_value=[(r1.TARGET,b'wrong')]), \
                patch.object(r1,'folder',return_value=Path(__file__).resolve().parent):
            with self.assertRaises(AssertionError):
                r1.enhanced_media()


if __name__=='__main__':
    unittest.main()
