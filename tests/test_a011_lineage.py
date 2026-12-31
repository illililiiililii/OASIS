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

    def test_no_old_or_arbitrary_cycle(self):
        for rev,key in ((VERSION,'cycle2'),(R4,'cycle3'),(R4,'../cycle1')):
            with self.assertRaises(ValueError):
                run('enhanced',ORDER[0],rev,key)
