"""Check profile and receipt separation without launching a CE or touching media."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import check_a011_transport as usb
from check_a011_cycle import run,VERSION
from check_a011_pair import folder,R2,R3,R4,R5,R6,R7,R8,R9,BT,BT8,INPUT8,INPUT9,check_delta,PREVIOUS,PROFILES,PREFIX,DISPLAY,DISPLAY7,INPUT7
from check_a011_readback import record,REVISIONS


class Revision(unittest.TestCase):
    def test_only_designated_module_changes(self):
        self.assertEqual(set(REVISIONS),{VERSION,R2,R3,R4,R5,R6,R7,R8,R9})
        self.assertEqual(PREVIOUS,{R2:VERSION,R3:R2,R4:R3,R5:R4,R6:R5,R7:R6,R8:R7,R9:R8})
        for profile in PROFILES:
            for new,prior in PREVIOUS.items():
                with self.subTest(profile=profile,version=new):
                    a,b=[record(profile,v) for v in (prior,new)]
                    extra={BT} if new==R8 and profile=='enhanced' else set()
                    self.assertEqual(a['files'].keys()|extra,b['files'].keys())
                    if extra:self.assertEqual(b['files'][BT],BT8)
                    expected=['i30nav.dll','i30usb.dll'] if new==R7 else [
                        'i30nav.dll' if new==R6 else 'i30usb.dll']
                    self.assertEqual([k for k in a['files'] if a['files'][k]!=b['files'][k]],
                                     [PREFIX+k for k in expected])
                    for k in ('rollback_pins','rollback'):
                        self.assertEqual(a[k],b[k])
                    if new in (R6,R7,R8):
                        if new==R8:
                            self.assertEqual(b['files'][PREFIX+'i30usb.dll'],INPUT8)
                            self.assertEqual(b['files'][PREFIX+'i30nav.dll'],DISPLAY7)
                            self.assertEqual(a['owned_clusters'],5719)
                            self.assertEqual(b['owned_clusters'],5720)
                        elif new==R7:
                            self.assertEqual(b['files'][PREFIX+'i30usb.dll'],INPUT7)
                            self.assertEqual(b['files'][PREFIX+'i30nav.dll'],DISPLAY7)
                            self.assertEqual(a['owned_clusters'],5718)
                            self.assertEqual(b['owned_clusters'],5719)
                        else:
                            self.assertEqual(b['files'][PREFIX+'i30nav.dll'],DISPLAY)
                            self.assertEqual(a['owned_clusters'],5716)
                            self.assertEqual(b['owned_clusters'],5718)
                        for step in ('install','no_release','before_release','conditional_restore'):
                            growth=0 if step=='conditional_restore' or (
                                step=='install' and profile=='enhanced') else (1 if new in (R7,R8) else 2)
                            self.assertEqual(b['stages'][step]['peak']-a['stages'][step]['peak'],growth)
                            self.assertEqual(a['stages'][step]['margin']-b['stages'][step]['margin'],growth)
                    else:
                        self.assertEqual(a['stages'],b['stages'])
                        self.assertEqual(a['owned_clusters'],b['owned_clusters'])
                    self.assertNotEqual(folder(profile,prior),folder(profile,new))
                    self.assertTrue(all(x!=y for x,y in zip(a['pins'],b['pins'],strict=True)))

    def test_same_size_r8_receiver_cannot_stand_in_for_r9(self):
        driver=PREFIX+'i30usb.dll'
        self.assertNotEqual(INPUT8,INPUT9)
        for profile in PROFILES:
            a,b=record(profile,R8),record(profile,R9)
            self.assertEqual((a['owned_clusters'],b['owned_clusters']),(5720,5720))
            self.assertEqual(a['files'][driver],INPUT8)
            self.assertEqual(b['files'][driver],INPUT9)
            check_delta(R9,profile,a,b,{driver})
            for stale in (a,dict(b,files=b['files']|{driver:INPUT8}),
                          dict(b,owned_clusters=5721),dict(b,files=b['files']|{BT:'0'*64})):
                with self.assertRaises(AssertionError):
                    check_delta(R9,profile,a,stale,{driver})

    def test_lab_knows_every_pinned_revision(self):
        from check_a011_cycle import lab,HOME
        expected={HOME/f'{v}-{p}-cycle1':(v,p) for v in REVISIONS for p in PROFILES}
        expected.update({HOME/f'{v}-{p}-cycle2':(v,p) for v in (R4,R5,R6,R7,R8,R9) for p in PROFILES})
        self.assertEqual(lab.a011_runs(),expected)
        with TemporaryDirectory() as tmp,patch.object(lab,'RUN',Path(tmp)/'A011-R10-base-cycle1'):
            lab.RUN.mkdir()
            with self.assertRaisesRegex(ValueError,'unrecognized'):
                lab._run_phase('install-prepared',[],'prepared',HOME,ordered=False,restore=False)
            self.assertEqual(list(lab.RUN.iterdir()),[])

    def test_no_unreviewed_outputs(self):
        for name in ('A011-R10','../A011-R1','',None):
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
            for key,value in (('version',VERSION),('version',R3),('version',R4),('version',R5),('version',R6),('version',R7),('version',R8),('version',R9),('profile','base'),('physical',True),
                              ('pins',record('enhanced')['pins']),('pins',record('enhanced',R3)['pins']),
                              ('pins',record('enhanced',R4)['pins']),('pins',record('enhanced',R5)['pins']),
                              ('pins',record('enhanced',R6)['pins']),('pins',record('enhanced',R7)['pins']),
                              ('rollback_pins',record('base',R2)['rollback_pins'])):
                (dest.parent/'restore-prepared.json').write_text(json.dumps(proof|{key:value}))
                with self.subTest(field=key),self.assertRaises(AssertionError):
                    usb.gate_for(dest,'enhanced',actual,R2)


if __name__=='__main__':
    unittest.main()
