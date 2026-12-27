"""Positive and adverse offline field cases, using a synthesized .061 inventory."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from gates45_check import baseline, PHASE
from gates47_results import MANAGER, RB
from test_oasis61_field import example
from oasis86_visit import assess,template
from oasis86_recovery import LOG


def fixture(phase):
    entries=baseline()[PHASE[phase]]
    rows=[]
    for name,v in entries.items():
        escaped=''.join('\\' if c=='/' else c if 32<ord(c)<127 and c!='%' else '%%%04x'%ord(c) for c in name)
        rows.append('APP \\DiskA'+escaped+' size='+str(v['bytes'])+' sha256='+v['sha256'])
    rows.append('APP_SUMMARY files=%d bytes=%d'%(len(entries),sum(v['bytes'] for v in entries.values())))
    return (example().replace(b'END PARTIAL',b'END OK').replace(b'1601',b'2026')
            .replace(b'CPU arch',b'SCREEN width=800 height=480\r\nCPU arch')
            .replace(b'free=1 total=4',b'free=67108864 total=262144000 available=67108864')
            .replace(b'APP_SUMMARY files=0 bytes=0','\r\n'.join(rows).encode()))


class Visit(unittest.TestCase):
    def setUp(self):
        td=TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root=Path(td.name)
        self.sheet=self.root/'observations.json'
        for sub in ('A','B'):
            (self.root/sub).mkdir()

    def run_pair(self,raw,stage='install-pre',b=None,**kwargs):
        for n,blob in [('A',raw),('B',raw if b is None else b)]:
            (self.root/n/LOG).write_bytes(blob)
        return assess(self.root,stage,**kwargs)

    def confirm(self,stage):
        form=template(stage)
        form['model']='GD13MY.KOR.SOP.00.061'
        for key in form['observations']:
            form['observations'][key]='PASS'
        self.sheet.write_text(json.dumps(form))

    def test_good_inventory_never_authorizes(self):
        for phase in PHASE:
            with self.subTest(phase=phase):
                raw=fixture(phase)
                self.confirm(phase)
                verdict=self.run_pair(raw,phase,checklist=self.sheet)
                self.assertEqual(verdict['installation'],'HOLD')
                if phase=='install-pre':
                    self.assertEqual(verdict['blockers'],['SW_missing','AAC_missing'])
                else:
                    self.assertEqual(verdict['decision'],'TECHNICAL_REVIEW_ONLY',verdict['blockers'])
                bad=self.run_pair(raw,'return-pre' if PHASE[phase]=='stock_app' else 'return-post')
                self.assertIn('incomplete_or_wrong_phase_inventory',bad['blockers'])

    def test_bad_state(self):
        good=fixture('install-pre')
        for token,replacement in [(b'END OK',b'END PARTIAL'),(b'year=2026',b'year=2000'),
            (b'width=800',b'width=1600'),(b'available=67108864',b'available=1'),
            (b'available=189579264',b'available=512'),(b'qpc_hz=32768',b'qpc_hz=0'),
            *[(baseline()['stock_app'][k]['sha256'].encode(),b'0'*64) for k in (MANAGER,RB)]]:
            self.assertIn(token,good)
            result=self.run_pair(good.replace(token,replacement))
            self.assertEqual(result['decision'],'STOP')
            self.assertNotIn('worksheet_required',result['blockers'])
        with self.assertRaises(ValueError):
            self.run_pair(good,b=good+b'x')

    def test_marker_stops_without_bench(self):
        raw=b'OASIS43 gate0_probe NEW\r\nBEGIN gate0_probe tick=7\r\nFAIL install.a_present tick=8\r\n'
        with patch('oasis86_visit.bench',side_effect=AssertionError):
            self.assertEqual(self.run_pair(raw,aac=self.root)['decision'],'STOP')

    def test_both_copies_replaced_after_capacity_check(self):
        from oasis86_recovery import phase_report
        raw=fixture('return-post')
        self.confirm('return-post')
        def swap(*a,**kw):
            for sub in ('A','B'):
                (self.root/sub/LOG).write_bytes(raw.replace(b'available=67108864',b'available=1'))
            return phase_report(*a,**kw)
        with patch('oasis86_visit.phase_report',side_effect=swap):
            r=self.run_pair(raw,'return-post',checklist=self.sheet)
        self.assertEqual(r['decision'],'STOP')
        self.assertIn('incomplete_or_wrong_phase_inventory',r['blockers'])
        self.assertNotIn('verified',r)

    def test_settings_not_equal_to_files(self):
        raw=fixture('return-post')
        self.confirm('return-post')
        form=json.loads(self.sheet.read_text())
        for k in ('user_settings_match','warning_priority','rear_entry_and_release','watchdog_and_cold_boot'):
            form['observations'][k]='FAIL'
        self.sheet.write_text(json.dumps(form))
        r=self.run_pair(raw,'return-post',checklist=self.sheet)
        self.assertEqual(len(r['blockers']),4)
        self.assertEqual(r['decision'],'STOP')
        self.sheet.write_text('{"a":1,"a":2}')
        with self.assertRaises(ValueError):
            self.run_pair(raw,'return-post',checklist=self.sheet)


if __name__=='__main__':
    unittest.main()
