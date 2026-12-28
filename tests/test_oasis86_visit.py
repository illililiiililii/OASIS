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
from oasis86_visit import assess,template,chain
from oasis86_recovery import LOG


def fixture(phase):
    entries=baseline()[PHASE[phase]]
    rows=[]
    for name,v in entries.items():
        escaped=''.join('\\' if c=='/' else c if 32<ord(c)<127 and c!='%' else '%%%04x'%ord(c) for c in name)
        rows.append('APP \\DiskA'+escaped+' size='+str(v['bytes'])+' sha256='+v['sha256'])
    rows.append('APP_SUMMARY files=%d bytes=%d'%(len(entries),sum(v['bytes'] for v in entries.values())))
    return (example().replace(b'END PARTIAL',b'END OK').replace(b'1601',b'2026')
            .replace(b'utc=implausible', b'utc=unverified')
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

    def history(self, overrides):
        for hour,stage in enumerate(PHASE,1):
            raw=overrides.get(stage,fixture(stage).replace(b'hour=1 ',('hour=%d '%hour).encode()))
            for sub in ('A','B'):
                p=self.root/stage/sub
                p.mkdir(parents=True,exist_ok=True)
                (p/LOG).write_bytes(raw)
        return chain(self.root)

    def test_recovery_timeline(self):
        ok=self.history({})
        self.assertEqual(ok['inventory_history'],list(PHASE))
        self.assertEqual((ok['decision'],ok['installation']),('TECHNICAL_REVIEW_ONLY','HOLD'))
        self.assertNotIn('DiskA',json.dumps(ok))
        duplicate=self.history({'return-post':fixture('install-pre')})
        self.assertIn('duplicate_gate_snapshot',duplicate['blockers'])
        raw=fixture('return-pre').replace(b'hour=1 ',b'hour=2 ')
        self.assertIn('time_order_uncertain',self.history({'return-pre':raw})['blockers'])
        raw=fixture('install-post').replace(b'207085568',b'207081472').replace(b'hour=1 ',b'hour=2 ')
        self.assertIn('device_geometry_changed',self.history({'install-post':raw})['blockers'])

    def test_space_comparison_after_identical_hashes(self):
        from oasis86_brief import brief
        def snapshot(stage,hour,free,available):
            raw=fixture(stage).replace(b'hour=1 ',f'hour={hour} '.encode())
            old=b'free=67108864 total=262144000 available=67108864'
            assert raw.count(old)==4
            return raw.replace(old,f'free={free} total=262144000 available={available}'.encode(),1)

        a=67108864
        # An APP installation itself consumes space. Compare like for like.
        states={k:snapshot(k,i,a-2097152,a-2097152)
                for k,i in [('install-post',2),('return-pre',3)]}
        normal=self.history(states)
        self.assertEqual(normal['decision'],'TECHNICAL_REVIEW_ONLY')
        self.assertEqual([s['free_delta'] for s in normal['space_changes']],[0,0])
        self.assertIn('FAT',brief(normal))
        for size in (969*512,959*512,512,-512):
            with self.subTest(size=size):
                r=self.history({**states,'return-post':snapshot('return-post',4,a-size,a-size)})
                self.assertEqual((r['decision'],r['stopped_at'],r['installation']),('STOP','return-post','HOLD'))
                self.assertEqual(r['blockers'],['app_capacity_changed'])
                self.assertEqual(r['space_changes'][-1]['free_delta'],-size)
                self.assertIn(f"{-size:+,} B",brief(r))
        r=self.history({'return-pre':snapshot('return-pre',3,a,a-512)})
        self.assertEqual(r['stopped_at'],'return-pre')
        self.assertEqual(r['space_changes'][-1]['available_delta'],-512)

    def test_timing_memory_and_kit_must_match_gate(self):
        from copy import deepcopy
        self.confirm('install-pre')
        sw=dict(header=dict(hz=32768),sessions=[dict(codec='test',ms_per_frame=8,
            decode_plus_conversion_ms={},summary=dict(free_min=120000000))])
        mode=dict(over_frame_duration=0,free_min=116000000)
        aac=dict(hz=32768,free_at_start=120000000,RAW=mode.copy(),ADTS=mode.copy())
        ref={k:dict(kit_files_verified=True,result=x) for k,x in [('SW',sw),('AAC',aac)]}
        for label in ('SW','AAC'):
            for change in ('ok','incomplete_kit','timer_mismatch','memory_mismatch'):
                cases=deepcopy(ref)
                entry=cases[label]
                b=entry['result']
                if change=='incomplete_kit':
                    entry['kit_files_verified']=False
                elif change=='timer_mismatch':
                    (b['header'] if label=='SW' else b)['hz']=1000000
                elif change=='memory_mismatch':
                    (b['sessions'][0]['summary'] if label=='SW' else b['ADTS'])['free_min']=207085569
                with self.subTest(label=label,change=change),patch('oasis86_visit.bench',side_effect=lambda k,p:cases[k]):
                    result=self.run_pair(fixture('install-pre'),checklist=self.sheet,sw=self.root,aac=self.root)
                    self.assertEqual(result['installation'],'HOLD')
                    if change=='ok':
                        self.assertEqual(result['decision'],'TECHNICAL_REVIEW_ONLY')
                    else:
                        self.assertEqual(result['decision'],'STOP')
                        self.assertEqual(result['blockers'],[label+'_'+change])

    def test_archive_alone_does_not_confirm_preferences(self):
        self.history({})
        folder=self.root/'forms'
        folder.mkdir()
        for phase in PHASE:
            self.confirm(phase)
            self.sheet.replace(folder/(phase+'.json'))
        ok=chain(self.root,folder)
        self.assertEqual(ok['worksheet_history'],list(PHASE))
        self.assertEqual((ok['decision'],ok['installation']),('TECHNICAL_REVIEW_ONLY','HOLD'))
        p=folder/'return-post.json'
        d=json.loads(p.read_bytes())
        for key in ('navigation_preferences','saved_locations','radio_and_volume','paired_devices','display_and_clock'):
            d['observations'][key]='FAIL'
            p.write_text(json.dumps(d))
            result=chain(self.root,folder)
            self.assertEqual(result['stopped_at'],'return-post')
            self.assertEqual(result['decision'],'STOP')
            self.assertEqual(result['blockers'],[key+'_FAIL'])
            d['observations'][key]='PASS'
        p.write_bytes((folder/'install-post.json').read_bytes())
        self.assertEqual(chain(self.root,folder)['blockers'],['worksheet_invalid'])
        (folder/'install-pre.json').unlink()
        missing=chain(self.root,folder)
        self.assertEqual((missing['stopped_at'],missing['worksheet_history']),('install-pre',[]))

    def test_stop_before_fetching_future_records(self):
        p=self.root/'install-pre'/'A'
        p.mkdir(parents=True)
        (p/LOG).write_bytes(b'OASIS43 gate0_probe NEW\r\nBEGIN gate0_probe tick=7\r\nFAIL install.a_present tick=8\r\n')
        r=chain(self.root)
        self.assertEqual((r['decision'],r['stopped_at'],r['inventory_history']),('STOP','install-pre',[]))

    def test_invalid_calendar(self):
        raw=fixture('install-pre')
        self.assertEqual(self.run_pair(raw.replace(b'month=1 ',b'month=13 '))['decision'],'STOP')
        self.assertEqual(self.run_pair(raw.replace(b'utc=unverified',b'utc=implausible'))['decision'],'STOP')
        for invalid in (b'month=1 month=1 ',b'month=+1 '):
            with self.assertRaises(ValueError):
                self.run_pair(raw.replace(b'month=1 ',invalid))

    def test_field_brief(self):
        from oasis86_brief import brief
        stage='return-post'
        raw=fixture(stage)
        report=self.run_pair(raw,stage)
        text=brief(report)
        self.assertIn('중단',text)
        self.assertIn('worksheet_required',text)
        self.assertIn('119개',text)
        self.assertNotIn('explorer.exe',text)
        self.assertNotIn('sha256',text)
        self.confirm(stage)
        text=brief(self.run_pair(raw,stage,checklist=self.sheet))
        self.assertIn('기술 검토만 가능',text)
        self.assertIn('보류',text)
        with self.assertRaises(ValueError):
            brief(dict(report,installation='GO'))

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
