"""Check profile and receipt separation without launching a CE or touching media."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import check_a011_transport as usb
from check_a011_cycle import run,VERSION
from check_a011_pair import folder,R2,R3,R4,R5,R6,R7,R8,R9,R10,R11,R12,R13,INPUT13,INPUT12,INPUT11,RADIO,RADIO10,INPUT10,DISPLAY10,BT,BT8,INPUT8,INPUT9,check_delta,PREVIOUS,PROFILES,PREFIX,DISPLAY,DISPLAY7,INPUT7
from check_a011_readback import record,REVISIONS


class Revision(unittest.TestCase):
    def test_only_designated_module_changes(self):
        self.assertEqual(set(REVISIONS),{VERSION,R2,R3,R4,R5,R6,R7,R8,R9,R10,R11,R12,R13})
        self.assertEqual(PREVIOUS,{R2:VERSION,R3:R2,R4:R3,R5:R4,R6:R5,R7:R6,R8:R7,R9:R8,R10:R9,R11:R10,R12:R11,R13:R12})
        for profile in PROFILES:
            for new,prior in PREVIOUS.items():
                with self.subTest(profile=profile,version=new):
                    a,b=[record(profile,v) for v in (prior,new)]
                    extra={BT} if new==R8 and profile=='enhanced' else set()
                    if new==R10 and profile=='enhanced':extra={RADIO}
                    self.assertEqual(a['files'].keys()|extra,b['files'].keys())
                    if extra=={BT}:self.assertEqual(b['files'][BT],BT8)
                    if extra=={RADIO}:self.assertEqual(b['files'][RADIO],RADIO10)
                    expected=['i30nav.dll','i30usb.dll'] if new in (R7,R10) else [
                        'i30nav.dll' if new==R6 else 'i30usb.dll']
                    self.assertEqual([k for k in a['files'] if a['files'][k]!=b['files'][k]],
                                     [PREFIX+k for k in expected])
                    for k in ('rollback_pins','rollback'):
                        self.assertEqual(a[k],b[k])
                    if new==R13:
                        self.assertEqual((a['owned_clusters'],b['owned_clusters']),(5723,5724))
                        check_delta(new,profile,a,b,{PREFIX+'i30usb.dll'})
                        for step,growth in dict(install=int(profile=='base'),before_release=1,
                                                no_release=1,conditional_restore=0).items():
                            self.assertEqual(b['stages'][step]['peak']-a['stages'][step]['peak'],growth)
                            self.assertEqual(a['stages'][step]['margin']-b['stages'][step]['margin'],growth)
                    elif new==R10:
                        self.assertEqual(b['files'][PREFIX+'i30usb.dll'],INPUT10)
                        self.assertEqual(b['files'][PREFIX+'i30nav.dll'],DISPLAY10)
                        self.assertEqual((a['owned_clusters'],b['owned_clusters']),(5720,5723))
                        delta={PREFIX+k for k in expected}|extra
                        check_delta(new,profile,a,b,delta)
                        for k in delta:
                            with self.assertRaises(AssertionError):
                                check_delta(new,profile,a,b,delta-{k})
                            with self.assertRaises(AssertionError):
                                check_delta(new,profile,a,dict(b,files=b['files']|{k:'0'*64}),delta)
                        growth=(3,3,3,0) if profile=='base' else (1,4,3,0)
                        steps=('install','before_release','no_release','conditional_restore')
                        for step,shift in zip(steps,growth,strict=True):
                            self.assertEqual(b['stages'][step]['peak']-a['stages'][step]['peak'],shift)
                            self.assertEqual(a['stages'][step]['margin']-b['stages'][step]['margin'],shift)
                    elif new in (R6,R7,R8):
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

    def test_r13_requires_new_receiver_chain_and_previous_rollback(self):
        from oasis_a011_release import expected_chains,require_chains
        driver=PREFIX+'i30usb.dll'
        counts=expected_chains(R13)
        self.assertEqual(counts,expected_chains(R12)|{driver:498})
        self.assertEqual(sum(counts.values()),5724)
        events={k:dict(clusters=n) for k,n in counts.items()}
        require_chains(R13,events)
        with self.assertRaises(ValueError):require_chains(R12,events)
        with self.assertRaises(ValueError):require_chains(R13,events|{driver:dict(clusters=497)})
        with self.assertRaises(ValueError):
            require_chains(R13,events|{driver:dict(clusters=497),PREFIX+'i30nav.dll':dict(clusters=67)})
        for profile in PROFILES:
            a,b=record(profile,R12),record(profile,R13)
            self.assertEqual(a['files'][driver],INPUT12)
            self.assertEqual(b['files'],a['files']|{driver:INPUT13})
            for stale in (a,dict(b,rollback_pins=[]),dict(b,owned_clusters=5723),
                          dict(b,files=a['files']),dict(b,stages=a['stages'])):
                with self.assertRaises(AssertionError):check_delta(R13,profile,a,stale,{driver})

    def test_r12_preserves_r11_layout_and_rejects_same_size_fallback(self):
        from oasis_a011_release import expected_chains,require_chains
        driver=PREFIX+'i30usb.dll'
        counts=expected_chains(R12)
        self.assertEqual(counts,expected_chains(R11))
        self.assertEqual((counts[driver],sum(counts.values())),(497,5723))
        events={k:dict(clusters=n) for k,n in counts.items()}
        require_chains(R12,events)
        with self.assertRaises(ValueError):
            require_chains(R12,events|{driver:dict(clusters=496)})
        for profile in PROFILES:
            a,b=record(profile,R11),record(profile,R12)
            self.assertEqual(a['files'][driver],INPUT11)
            self.assertEqual(b['files'],a['files']|{driver:INPUT12})
            check_delta(R12,profile,a,b,{driver})
            for stale in (a,dict(b,rollback_pins=[]),dict(b,owned_clusters=5722),
                          dict(b,files=b['files']|{driver:INPUT10})):
                with self.assertRaises(AssertionError):
                    check_delta(R12,profile,a,stale,{driver})

    def test_r11_only_replaces_the_matched_receiver(self):
        driver=PREFIX+'i30usb.dll'
        for profile in PROFILES:
            a,b=record(profile,R10),record(profile,R11)
            self.assertEqual(a['files'][driver],INPUT10)
            self.assertEqual(b['files'][driver],INPUT11)
            self.assertEqual(a['stages'],b['stages'])
            check_delta(R11,profile,a,b,{driver})
            for stale in (a,dict(b,files=b['files']|{driver:INPUT10}),dict(b,owned_clusters=5724),
                          dict(b,rollback='wrong'),dict(b,files=b['files']|{BT:'0'*64})):
                with self.assertRaises(AssertionError):
                    check_delta(R11,profile,a,stale,{driver})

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
        expected.update({HOME/f'{v}-{p}-cycle2':(v,p) for v in (R4,R5,R6,R7,R8,R9,R10,R11,R12,R13) for p in PROFILES})
        self.assertEqual(lab.a011_runs(),expected)
        with TemporaryDirectory() as tmp,patch.object(lab,'RUN',Path(tmp)/f'A011-R{len(REVISIONS)+1}-base-cycle1'):
            lab.RUN.mkdir()
            with self.assertRaisesRegex(ValueError,'unrecognized'):
                lab._run_phase('install-prepared',[],'prepared',HOME,ordered=False,restore=False)
            self.assertEqual(list(lab.RUN.iterdir()),[])

    @patch('check_a011_cycle.setup',side_effect=AssertionError('negative test must not boot'))
    def test_no_unreviewed_outputs(self,setup):
        future=f'A011-R{len(REVISIONS)+1}'
        self.assertNotIn(future,REVISIONS)
        for name in (future,'../A011-R1','',None):
            with self.assertRaises(ValueError):
                run('enhanced','install-prepared',name)
            with self.assertRaises(ValueError):
                folder('enhanced',name)
            setup.assert_not_called()
            with self.assertRaises(ValueError):
                record('enhanced',name)

    def test_foreign_restore_cannot_reach_release(self):
        with TemporaryDirectory() as tmp,patch.object(usb,'plan',side_effect=RuntimeError('early release')):
            dest=Path(tmp)/'restore-applied'
            dest.mkdir()
            actual=record('enhanced',R2)
            proof=dict(version=R2,profile='enhanced',physical=False,
                       pins=actual['pins'],rollback_pins=actual['rollback_pins'])
            for key,value in (('version',VERSION),('version',R3),('version',R4),('version',R5),('version',R6),('version',R7),('version',R8),('version',R9),('version',R10),('version',R11),('version',R12),('version',R13),('profile','base'),('physical',True),
                              ('pins',record('enhanced')['pins']),('pins',record('enhanced',R3)['pins']),
                              ('pins',record('enhanced',R4)['pins']),('pins',record('enhanced',R5)['pins']),
                              ('pins',record('enhanced',R6)['pins']),('pins',record('enhanced',R7)['pins']),
                              ('rollback_pins',record('base',R2)['rollback_pins'])):
                (dest.parent/'restore-prepared.json').write_text(json.dumps(proof|{key:value}))
                with self.subTest(field=key),self.assertRaises(AssertionError):
                    usb.gate_for(dest,'enhanced',actual,R2)


if __name__=='__main__':
    unittest.main()
