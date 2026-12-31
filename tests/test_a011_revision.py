"""Check profile and receipt separation without launching a CE or touching media."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import check_a011_transport as usb
from check_a011_cycle import run,VERSION
from check_a011_pair import folder,R2,R3,R4,R5,PREVIOUS,PROFILES,PREFIX
from check_a011_readback import record,REVISIONS


class Revision(unittest.TestCase):
    def test_only_receiver_changes(self):
        self.assertEqual(set(REVISIONS),{VERSION,R2,R3,R4,R5})
        self.assertEqual(PREVIOUS,{R2:VERSION,R3:R2,R4:R3,R5:R4})
        for profile in PROFILES:
            for new,prior in PREVIOUS.items():
                with self.subTest(profile=profile,version=new):
                    a,b=[record(profile,v) for v in (prior,new)]
                    self.assertEqual(a['files'].keys(),b['files'].keys())
                    self.assertEqual([k for k in a['files'] if a['files'][k]!=b['files'][k]],
                                     [PREFIX+'i30usb.dll'])
                    for k in ('stages','rollback_pins','rollback','owned_clusters'):
                        self.assertEqual(a[k],b[k])
                    self.assertNotEqual(folder(profile,prior),folder(profile,new))
                    self.assertTrue(all(x!=y for x,y in zip(a['pins'],b['pins'],strict=True)))

    def test_no_unreviewed_outputs(self):
        for name in ('A011-R6','../A011-R1','',None):
            with self.assertRaises(ValueError):
                run('enhanced','install-prepared',name)
            with self.assertRaises(ValueError):
                folder('enhanced',name)
            with self.assertRaises(ValueError):
                record('enhanced',name)

    def test_foreign_restore_cannot_reach_release(self):
        with TemporaryDirectory() as tmp,patch.object(usb,'plan',side_effect=RuntimeError('early release')):
            dest=Path(tmp)/'restore-applied'
            dest.mkdir()
            actual=record('enhanced',R2)
            proof=dict(version=R2,profile='enhanced',physical=False,
                       pins=actual['pins'],rollback_pins=actual['rollback_pins'])
            for key,value in (('version',VERSION),('version',R3),('version',R4),('version',R5),('profile','base'),('physical',True),
                              ('pins',record('enhanced')['pins']),('pins',record('enhanced',R3)['pins']),
                              ('pins',record('enhanced',R4)['pins']),('pins',record('enhanced',R5)['pins']),
                              ('rollback_pins',record('base',R2)['rollback_pins'])):
                (dest.parent/'restore-prepared.json').write_text(json.dumps(proof|{key:value}))
                with self.subTest(field=key),self.assertRaises(AssertionError):
                    usb.gate_for(dest,'enhanced',actual,R2)


if __name__=='__main__':
    unittest.main()
