"""Read only the published OASIS 89 evidence. No CE workspace or device needed."""
import json
import re
from hashlib import sha256
from pathlib import Path
from unittest import TestCase

from PIL import Image

DOC=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis89'


def read(name):
    return json.loads((DOC/(name+'.json')).read_bytes())


class Closeout(TestCase):
    def test_report_covers_all_35_once(self):
        detail=(DOC/'FEATURES.md').read_text(encoding='utf8')
        rows=re.findall(r'^\|(\d+)\|[^|]+\|[^|]+\|([^|]+)\|',detail,re.M)
        self.assertEqual([int(k) for k,_ in rows],list(range(1,36)))
        report=(DOC/'REPORT.md').read_text(encoding='utf8')
        table=re.findall(r'^\|([^|]+)\|(\d+)\|([0-9, ]+)\|$',report,re.M)
        self.assertEqual(len(table),6)
        ids=[]
        aliases={'제품 동작 완료¹':'지정 PC 범위에서 완료','제품 동작 완료²':'지정 PC 범위에서 완료',
                 '실기 검증 대기':'실기 확인 대기'}
        for label,n,values in table:
            actual=[int(i) for i in values.split(',')]
            self.assertEqual(len(actual),int(n))
            self.assertEqual(actual,[int(k) for k,s in rows if aliases.get(s,s)==label])
            ids.extend(actual)
        self.assertEqual(sorted(ids),list(range(1,36)))

    def test_each_cost_matches_its_source_and_every_guest_record_matches(self):
        common=read('publish20')['equal']
        totals={}
        for pair in ('publish','replay','historical','repeat','cache','cells','suffix','growth'):
            proof=read(pair+'20')
            self.assertIs(proof['invariant'],True)
            self.assertEqual(proof['conflicts'],{})
            self.assertEqual(proof['equal'],common)
            for tag,cost in zip((proof['original'],proof['observed']),proof['cost'],strict=True):
                case=read(tag)
                self.assertEqual(cost,totals.setdefault(tag,cost))
                meta=case['completion']
                self.assertEqual(cost,{k:meta[k] for k in ('end','cpu_ns','wall_ns','replace_retries')})
                self.assertEqual(meta['screenshots'],common['lcd'])
                self.assertEqual(meta['cadence89'],common['cadence89'])
                self.assertEqual(case['full'],common['first_complete'])
                self.assertEqual(case['first8'],common['first8'])
                self.assertEqual(case['hash'],common['rear'])
                self.assertTrue(case['returned'])
        self.assertEqual(len(totals),6)

    def test_failed_panel_deadlines_stay_visible(self):
        for case,complete,settings in (('Station4',False,False),('Samples1',False,True),
                                       ('Station5',True,True),('Samples2',True,True)):
            report=read('alone89map'+case)
            self.assertIs(report['complete'],complete)
            self.assertIs(report['settings_ok'],settings)
            self.assertFalse(report['passed'])
            self.assertFalse(report['initial_within_16s'])
            obs=report['panel']
            self.assertFalse(obs['phone'] or obs['physical'] or obs['marker'])
            if complete:
                self.assertGreaterEqual(obs['events'][0]['tick']-obs['ready'],16*32768)
                self.assertEqual(obs['settings']['after'],obs['settings']['before'])

    def test_gallery_bytes_and_dimensions(self):
        lookup={'Samples2':dict(zip(('bt','usb','long','error'),
                                    ('sample0','sample1','sample2','sample3'),strict=True)),
                'Station5':{'home':'station-restored','dial':'station','map':'navi-map'}}
        for case,items in lookup.items():
            hashes=read('alone89map'+case)['images']
            prefix='player89-' if case=='Samples2' else 'fm89-'
            for name,source in items.items():
                path=DOC/(prefix+name+'.png')
                self.assertEqual(sha256(path.read_bytes()).hexdigest(),hashes[source+'.png'])
                with Image.open(path) as im:
                    self.assertEqual((im.mode,im.size),('RGB',(800,480)))
                    im.verify()
        report=(DOC/'REPORT.md').read_text(encoding='utf8')
        for rel in re.findall(r'\]\(([^)\n]+)\)',report):
            if not rel.startswith(('https://','http://')):
                self.assertTrue((DOC/rel.split('#')[0]).exists(),rel)
