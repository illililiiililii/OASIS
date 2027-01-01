"""No CE. Protect both phases of a second menu cycle against restart or mixing."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json

import check_a011_lineage as chain
from check_a011_cycle import run,VERSION
from check_a011_lineage import R4,ORDER,record


class Repeat(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home=Path(tmp.name).resolve()
        self.enterContext(patch.object(chain,'HOME',home))
        seed=home/'seed'
        seed.touch()
        self.enterContext(patch.object(chain,'SEED',(seed,'seed')))
        self.a=home/f'{R4}-enhanced-cycle1'
        self.b=home/f'{R4}-enhanced-cycle2'
        self.a.mkdir()
        self.b.mkdir()
        data=record('enhanced',R4)
        self.head=dict(version=R4,profile='enhanced',physical=False,seed=dict(pin='seed'),
                       pins=data['pins'],rollback_pins=data['rollback_pins'])
        self.row=dict(self.head)
        self.journals=[chain.SEED]
        for i,step in enumerate(ORDER):
            self.row[step]=dict(pin=str(i))
            f=self.a/step/'writes.bin'
            f.parent.mkdir()
            f.touch()
            self.journals.append((f,str(i)))
        self.row['restore-cold'].update(app_count=119,settings_count=18,marker=None,
            cold_menu=True,overlay_sectors=[0,0,21],media={'extents':12})
        self.row['restore-applied'].update(media={'extents':12})
        self.last=self.a/'restore-cold.json'
        self.last.write_text(json.dumps(self.row))

    def test_r14_cannot_borrow_other_restore_receipts(self):
        with patch.object(chain,'prefix',return_value=([],{'receipt':chain.R13_RETURN})):
            with self.assertRaisesRegex(ValueError,'wrong R14'):
                chain.check_inputs(self.b,'enhanced',chain.R14,ORDER[0],[])
            with self.assertRaisesRegex(ValueError,'unrecognized first'):
                chain.audit_start('enhanced',chain.R14,'cycle2')

    def check(self,js,step=ORDER[0]):
        chain.check_inputs(self.b,'enhanced',R4,step,js)

    def test_full_chain_through_last_boot(self):
        js=list(self.journals)
        current=dict(self.head,first_return=chain.prefix(self.b,'enhanced',R4)[1])
        for step in ORDER:
            self.check(js,step)
            f=self.b/step/'writes.bin'
            f.parent.mkdir()
            f.touch()
            current[step]=dict(pin=step)
            (self.b/(step+'.json')).write_text(json.dumps(current))
            js.append((f,step))
        current.pop('restore-cold')
        current['first_return']['receipt']='different'
        (self.b/'restore-applied.json').write_text(json.dumps(current))
        with self.assertRaises(AssertionError):
            self.check(js[:-1],ORDER[-1])

    def test_reseed_reordering_and_pin_change(self):
        js=self.journals
        for wrong in (js[:1],js[1:],js[:-1],js[::-1],js+js[1:2],js[:-1]+[(js[-1][0],'other')]):
            with self.assertRaises(ValueError):
                self.check(wrong)

    def test_second_r13_restoration_cannot_use_unsettled_menu(self):
        report=self.b/'install-cold'/'report.json'
        report.parent.mkdir()
        report.write_text('invalid')
        good={'install-cold':{'pin':chain.SECOND_JOURNAL}}
        bad={'install-cold':{'pin':'unsettled'}}
        with patch.object(chain,'read_receipt',return_value=(good,chain.SECOND_COLD)):
            with self.assertRaisesRegex(ValueError,'wrong second'):
                chain.require_cold(self.b,bad)
            with self.assertRaisesRegex(ValueError,'changed second'):
                chain.require_cold(self.b,good)
            with patch.object(chain,'SECOND_REPORT',chain.lab.file_hash(report)):
                chain.require_cold(self.b,good|{'restore-prepared':{}})
        with patch.object(chain,'read_receipt',return_value=(bad,chain.SECOND_COLD)):
            with self.assertRaisesRegex(ValueError,'wrong second'):
                chain.require_cold(self.b,bad)

    def test_wrong_return(self):
        for key,value in (('app_count',125),('settings_count',17),('marker','01'),
                          ('cold_menu',False),('overlay_sectors',[1,0,21]),('media',{})):
            row=deepcopy(self.row)
            row['restore-cold'][key]=value
            self.last.write_text(json.dumps(row))
            with self.subTest(key=key),self.assertRaises(ValueError):
                self.check(self.journals)
        for key,value in (('version',VERSION),('physical',True),('profile','base'),
                          ('rollback_pins',record('base',R4)['rollback_pins'])):
            self.last.write_text(json.dumps(self.row|{key:value}))
            with self.subTest(key=key),self.assertRaises(AssertionError):
                self.check(self.journals)

    def test_current_repeat_uses_only_its_own_return(self):
        for version in ('A011-R10','A011-R11','A011-R12','A011-R13'):
            for profile in ('base','enhanced'):
                with self.subTest(version=version,profile=profile):
                    name=f'{version}-{profile}'
                    first=chain.HOME/(name+'-cycle1')
                    second=chain.HOME/(name+'-cycle2')
                    first.mkdir()
                    second.mkdir()
                    info=record(profile,version)
                    row=dict(self.row,version=version,profile=profile,pins=info['pins'],
                             rollback_pins=info['rollback_pins'])
                    receipt=first/'restore-cold.json'
                    receipt.write_text(json.dumps(row))
                    journals=[chain.SEED]
                    for step in ORDER:
                        f=first/step/'writes.bin'
                        f.parent.mkdir()
                        f.touch()
                        journals.append((f,row[step]['pin']))
                    chain.check_inputs(second,profile,version,ORDER[0],journals)
                    with self.assertRaises(ValueError):
                        chain.check_inputs(second,profile,version,ORDER[0],self.journals)
                    other={'A011-R11':'A011-R10','A011-R13':'A011-R12'}.get(version,'A011-R11')
                    row['pins']=record(profile,other)['pins']
                    receipt.write_text(json.dumps(row))
                    with self.assertRaises(AssertionError):
                        chain.check_inputs(second,profile,version,ORDER[0],journals)

    def test_repeat_allowlist_matches_the_launcher_and_excludes_old_preflight(self):
        from check_a011_readback import REVISIONS
        expected={f'A011-R{i}' for i in range(4,15)}
        self.assertEqual(set(chain.lab.A011_REPEAT),expected)
        self.assertTrue(expected<=REVISIONS.keys())
        runs=chain.lab.a011_runs()
        self.assertEqual({pair for dest,pair in runs.items() if dest.name.endswith('-cycle2')},
                         {(v,p) for v in expected for p in ('base','enhanced')})
        for v in ('A011-R1','A011-R2','A011-R3','A011-R15','A011-R99'):
            with self.assertRaisesRegex(ValueError,'one named PC profile'):
                run('enhanced','preflight',v,'cycle2')

    def test_repeat_audit_requires_the_exact_prior_six_and_physical_scope(self):
        from check_a011_pair import R13
        version=R13
        name=f'{version}-enhanced'
        first=chain.HOME/(name+'-cycle1')
        second=chain.HOME/(name+'-cycle2')
        first.mkdir()
        second.mkdir()
        info=record('enhanced',version)
        row=deepcopy(self.row)
        row.update(version=version,pins=info['pins'],rollback_pins=info['rollback_pins'])
        for side in ('restore-applied','restore-cold'):
            row[side]['raw']=dict(members=119,differing=0,owned=322419)
        for step in ORDER:
            f=first/step/'writes.bin'
            f.parent.mkdir()
            f.touch()
            row[step]['pin']=chain.lab.file_hash(f)
        chain.SEED=(chain.SEED[0],row[ORDER[0]]['pin'])
        row['seed']['pin']=chain.SEED[1]
        receipt=first/'restore-cold.json'
        receipt.write_text(json.dumps(row))
        def start():
            return chain.audit_start('enhanced',version,'cycle2')
        with self.assertRaisesRegex(ValueError,'unrecognized first return'):start()
        with patch.object(chain,'R13_RETURN',chain.lab.file_hash(receipt)):
            root,js,proof,raw=start()
            self.assertEqual((root,len(js),raw['owned']),(second,7,322419))
            chain.verify_origin(dict(first_return=proof),proof)
            chain.verify_origin({},None)
            for current,expected in (({},proof),({'first_return':None},None),
                    ({'first_return':proof},None),({'first_return':dict(proof,media={})},proof)):
                with self.assertRaises(ValueError):chain.verify_origin(current,expected)
            js[3][0].write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'wrong initial journal'):start()
        for side in ('restore-applied','restore-cold'):
            row[side]['raw']['owned']-=1
        receipt.write_text(json.dumps(row))
        with patch.object(chain,'R13_RETURN',chain.lab.file_hash(receipt)):
            with self.assertRaisesRegex(ValueError,'wrong restored APP'):start()
        for profile,revision,cycle in [('base',version,'cycle2'),('enhanced',R4,'cycle2'),
                                         ('enhanced',version,'cycle3')]:
            with self.assertRaises(ValueError):chain.audit_start(profile,revision,cycle)

    def test_second_cold_identity_is_explicit_and_cannot_be_the_first(self):
        first,second='a'*64,'b'*64
        check=chain.check_install_pin
        check('cycle1',first,first)
        check('cycle2',second,first,second)
        for c,got,pin in [('cycle1',second,None),('cycle1',first,first),
                          ('cycle2',second,None),('cycle2',first,first),
                          ('cycle2',second,first),('cycle2','invalid','invalid')]:
            with self.assertRaises(ValueError):check(c,got,first,pin)

    def test_no_old_or_arbitrary_cycle(self):
        for rev,key in ((VERSION,'cycle2'),(R4,'cycle3'),(R4,'../cycle1')):
            with self.assertRaises(ValueError):
                run('enhanced',ORDER[0],rev,key)
