"""Local scratch media only. The faux Gate inventory never grants installation approval."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO

import oasis87_media as m
from oasis87_visit import task,describe
import oasis87_visit as visit
from test_oasis86_visit import fixture
from oasis86_visit import template


def gate(stage='G1',width=1600):
    hour=int(stage[1])
    raw=fixture(m.STAGES[stage]).replace(b'width=800',f'width={width}'.encode())
    raw=raw.replace(b'hour=1 ',f'hour={hour} '.encode())
    return raw.replace(b' utc=unverified',(
        f' local_year=2026 local_month=1 local_day=1 local_hour={9+hour}'
        ' local_minute=0 tz_id=1 bias_minutes=-540 utc=unverified').encode())


class Portable(unittest.TestCase):
    def setUp(self):
        scratch=tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.unit=Path(scratch.name)
        self.job=self.unit/'Evidence'
        self.drive=self.unit/'Diagnostic'
        self.drive.mkdir()
        self.job.mkdir()
        self.identity=dict(system={},model='simulation',serial='fictional')
        self.stage='G1'

    def command(self,cmd,check=lambda:None):
        return m.action(self.job,self.stage,self.identity,self.drive,cmd,check)

    def record(self,data):
        self.command('issue')
        self.command('check')
        file=self.drive/m.DIR/m.kit(self.stage)[1]
        file.write_bytes(data)
        self.command('A')
        return self.command('B')

    def panel(self,raw):
        proof=m.observation(self.stage,raw,'2026-01-01 0'+self.stage[1]+':00:00')
        m.write_new(self.job/(self.stage+'.panel'),json.dumps(proof).encode())

    def test_kst_with_frozen_utc_or_bad_zone(self):
        base=gate()
        for bad in (base.replace(b'second=1 ',b'second=0 '),
                    base.replace(b'second=1 ',b'second=8 '),
                    base.replace(b'tick=1010 ',b'tick=10 '),
                    base.replace(b'tick=1010 ',b'tick=4294967296 '),
                    base.replace(b'tz_id=1 ',b'tz_id=2 '),
                    base.replace(b'bias_minutes=-540 ',b'')):
            with self.subTest(end=bad[-200:]),self.assertRaises(ValueError):
                m.observation('G1',bad,'2026-01-01 01:00:00')
        with self.assertRaises(ValueError):
            m.observation('G1',base,'2026-01-01 10:00:00')

    def test_console_form_and_resumption_are_pc_only(self):
        from oasis86_visit import observations
        self.record(gate())
        phase=m.STAGES['G1']
        path=self.job/(phase+'.json')
        before=m.snapshot(self.drive,'G1')
        count=len(template(phase)['observations'])
        answers=['GD13MY.KOR.SOP.00.061','1','2','']+['1']*(count-3)+['기록저장']
        out=StringIO()
        with redirect_stdout(out),patch('builtins.input',side_effect=answers),patch(
                'oasis87_visit.disk',side_effect=AssertionError):
            task(self.job,'progress','G1')
            task(self.job,'worksheet','G1')
            task(self.job,'progress','G1')
            with self.assertRaises(ValueError):
                task(self.job,'worksheet','G1')
        self.assertEqual(observations(path,phase),['parked_supply_FAIL','rear_entry_and_release_UNKNOWN'])
        self.assertEqual(m.snapshot(self.drive,'G1'),before)
        for phrase in ('점검표 없음','이상·미확인 2','시각·화면 독립 증빙 누락','SW 미발급'):
            self.assertIn(phrase,out.getvalue())

    def test_worksheet_never_assumes_user_confirmation(self):
        self.record(gate())
        path=self.job/(m.STAGES['G1']+'.json')
        for text in ('Q','0','1 1'):
            with redirect_stdout(StringIO()),patch('builtins.input',side_effect=['GD13MY.KOR.SOP.00.061',text]):
                task(self.job,'worksheet','G1')
            self.assertFalse(path.exists())
        with redirect_stdout(StringIO()),patch('builtins.input',return_value=''):
            with self.assertRaises(ValueError):
                task(self.job,'worksheet','G1')
        (self.job/'G1.first').unlink()
        with redirect_stdout(StringIO()),self.assertRaises(ValueError):
            task(self.job,'progress','G1')

    def test_tick_wrap_and_low_resolution(self):
        raw=gate().replace(b'tick=10 ',b'tick=4294966796 ').replace(b'tick=1010 ',b'tick=500 ')
        self.assertEqual(m.clock_evidence(raw)[1:],(1000,1000,True))
        self.assertTrue(m.clock_evidence(gate().replace(b'tick=1010 ',b'tick=1890 '))[-1])

    def test_invalid_utc_still_reports_inventory(self):
        raw=gate().replace(b'utc=unverified',b'utc=implausible')
        self.record(raw)
        files,report=m.evidence(self.job,'G1')
        self.assertIn('verified',report)
        self.assertIn('UTC 미설정',describe(report,files[m.LOG]))
        with self.assertRaises(ValueError):
            self.panel(raw)

    def test_marker_gone_before_manager_cleanup(self):
        # Whole-command cut at the actual .061 directory removal in each direction.
        from gates45_check import baseline
        from oasis86_visit import inventory_snapshot
        import re
        pin=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis87/order.json'
        record=json.loads(pin.read_bytes())
        for side,stage,old in [('install','G2','stock_app'),('restore','G4','a009_app')]:
            cut=record[side]
            self.assertEqual(cut['hash_mismatch_at_removal'],['/application/ucomh_new.up'])
            self.assertEqual(cut['absent_before_final'],21)
            source=baseline()[old]['/application/ucomh_new.exe']
            self.assertEqual((source['bytes'],source['sha256']),
                             (cut['manager_up']['length'],cut['manager_up']['sha256']))
            raw=gate(stage,800)
            row=(r'APP \DiskA\Application\UComH_New.up size='+str(source['bytes'])+
                 ' sha256='+source['sha256']+'\r\n').encode()
            raw=re.sub(rb'APP_SUMMARY files=(\d+) bytes=(\d+)',lambda mt:row+
                ('APP_SUMMARY files=%d bytes=%d'%(int(mt[1])+1,int(mt[2])+source['bytes'])).encode(),raw)
            root=self.job/stage
            for n in ('A','B'):
                (root/n).mkdir(parents=True)
                (root/n/m.LOG).write_bytes(raw)
            result,_=inventory_snapshot(root,m.STAGES[stage])
            self.assertEqual(result['decision'],'STOP')
            self.assertNotIn('verified',result)
            self.assertIn('UComH_New.up',describe(result,raw))

    def test_residual_manager_only(self):
        from oasis86_visit import inventory_snapshot
        from hashlib import sha256
        import re
        for stage,empty in [('G1',False),('G4',True)]:
            raw=gate(stage,800)
            src=rb'(APP \\DiskA\\application\\ucomh_new\.)exe( size=\d+ sha256=[a-f0-9]{64})'
            match,=re.finditer(src,raw,re.I)
            up=match[1]+b'up'+match[2]
            if empty:
                up+=b'\r\n'+match[1]+b'exe size=0 sha256='+sha256(b'').hexdigest().encode()
                raw=raw.replace(b'APP_SUMMARY files=119 ',b'APP_SUMMARY files=120 ')
            raw=raw[:match.start()]+up+raw[match.end():]
            root=self.job/stage
            for n in ('A','B'):
                (root/n).mkdir(parents=True)
                (root/n/m.LOG).write_bytes(raw)
            report,_=inventory_snapshot(root,m.STAGES[stage])
            self.assertEqual(report['decision'],'STOP')
            self.assertNotIn('verified',report)
            self.assertIn('재설치 금지',describe(report,raw))
            self.assertNotIn('재설치 금지',describe(report,gate(stage,800)))

    def test_lifecycle(self):
        for stage,phase in m.STAGES.items():
            self.stage=stage
            if stage.startswith('G'):
                raw=gate(stage)
                self.assertEqual(self.record(raw)['blockers'],['screen_unconfirmed'])
                self.panel(raw)
                report,data=m.observed(self.job/phase,phase)
                self.assertIn('screen_unconfirmed',report['gate']['flags'])
                self.assertNotIn('blockers',report)
                self.assertEqual(data,raw)
                sheet=template(phase)
                sheet['model']='GD13MY.KOR.SOP.00.061'
                sheet['observations']=dict.fromkeys(sheet['observations'],'PASS')
                m.write_new(self.job/(phase+'.json'),json.dumps(sheet).encode())
            else:
                # Unaltered logs from the .061 CE benchmarks in OASIS 86.
                tag='stock86sw' if stage=='SW' else 'stock86e'
                fixture_path=m.WORK/'astra86/model'/tag/'A'/m.FILES[stage]
                if not fixture_path.exists():
                    self.skipTest('requires existing PC guest benchmark evidence')
                report=self.record(fixture_path.read_bytes())
                self.assertTrue(report['kit_files_verified'])
            self.assertEqual(self.command_result(stage),'HOLD')
        output=StringIO()
        with redirect_stdout(output):
            task(self.job,'form','G1')
            task(self.job,'chain','G1')
        # The old summary promoted a stopped G1 to review despite the recorded
        # CE AAC deadline misses, merely because all four APP sheets matched.
        self.assertNotIn('기술 검토만 가능',output.getvalue())
        self.assertIn('최초 중단 단계  install-pre',output.getvalue())
        self.assertGreaterEqual(output.getvalue().count('AAC 프레임 시간 초과'),2)
        self.assertIn('차량 설치',output.getvalue())
        self.assertNotIn('설치 승인',output.getvalue())
        self.assertEqual(m.snapshot(self.drive,'G4')[m.LOG],gate('G4'))

    def command_result(self,stage):
        return m.evidence(self.job,stage)[1]['installation']

    def test_partial_and_pending(self):
        with self.assertRaises(OSError):
            self.command('issue',lambda:(_ for _ in ()).throw(OSError('detached')))
        with self.assertRaises(FileExistsError):
            self.command('issue')
        self.assertFalse(list(self.drive.iterdir()))

    def test_disconnect_before_executable(self):
        calls=[]
        def guard():
            calls.append(1)
            if len(calls)==2:
                raise OSError('unplugged after the ticket')
        with self.assertRaises(OSError):
            self.command('issue',guard)
        self.assertTrue((self.drive/m.DIR/m.LOG).exists())
        self.assertFalse(list((self.drive/m.DIR).glob('*.exe')))
        self.assertFalse((self.job/'G1.issued').exists())
        with self.assertRaisesRegex(ValueError,'전용 매체'):
            self.command('issue')

    def test_late_payload_change_before_executable(self):
        def change():
            p=self.drive/m.DIR/m.LOG
            if p.exists():
                p.write_bytes(b'truncated')
        with self.assertRaisesRegex(ValueError,'직전 내용'):
            self.command('issue',change)
        self.assertFalse(list((self.drive/m.DIR).glob('*.exe')))

    def test_no_new_kit_after_switch_while_recycling(self):
        raw=gate()
        self.record(raw)
        self.panel(raw)
        self.stage='SW'
        def detached():
            if not (self.drive/m.DIR).exists():
                raise OSError('detached after retiring prior kit')
        with self.assertRaises(OSError):
            self.command('issue',detached)
        self.assertFalse(list(self.drive.iterdir()))
        self.assertEqual(m.evidence(self.job,'G1')[0][m.LOG],raw)
        self.assertFalse((self.job/'SW.issued').exists())

    def test_only_one_exe(self):
        dst=self.drive/m.DIR
        for kits in ({'log':b'a'},{'a.EXE':b'a','b.exe':b'b'}):
            with self.assertRaisesRegex(ValueError,'단일'):
                m.store(dst,kits)
            self.assertFalse(dst.exists())

    def test_departure_never_touches_a_device(self):
        fixture=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis86/packages.json'
        result=json.loads(fixture.read_bytes())
        with patch.object(visit,'disk',side_effect=AssertionError), patch.object(visit,'packages',return_value=result), \
             patch.object(visit,'_regular',return_value=type('Meta',(),{'st_size':72055334})), \
             patch.object(Path,'open',side_effect=lambda *_:StringIO()),patch.object(visit,'file_digest') as digest:
            digest.return_value.hexdigest.return_value='0'*64
            with self.assertRaisesRegex(ValueError,'설명서 원본'):
                visit.departure()
            digest.return_value.hexdigest.return_value='856947cf2d329ec492d0fcf827d37faff9c492160d44de316e35578357a56d53'
            self.assertIn('차량 작업은 계속 보류',visit.departure())
            result['packages']['retain118']['writes_rb']=True
            with self.assertRaisesRegex(ValueError,'구성 재검토'):
                visit.departure()

    def test_trigger_wrong_unit_and_missing_check(self):
        (self.drive/'install.a').write_bytes(b'x')
        with self.assertRaises(ValueError):
            self.command('issue')
        self.assertEqual((self.drive/'install.a').read_bytes(),b'x')
        (self.drive/'install.a').unlink()
        self.command('issue')
        with self.assertRaises(OSError):
            self.command('A')
        self.identity['serial']='other'
        with self.assertRaises(ValueError):
            self.command('check')

    def test_protected_identity(self):
        d=dict(volume='\\\\?\\Volume{faedf520-a234-1735-baad-fb0bdddcf123}\\',serial='fictional',
               letter='X',model='simulation',number=9,size=1024<<20,length=1000<<20,offset=32768)
        with patch.object(m,'GATE85',m.identify(d)['serial']):
            with self.assertRaises(ValueError):
                m.identify(d)
        for name,val in [('serial','000000'),('letter','C'),('volume','F:\\')]:
            with self.assertRaises(ValueError):
                m.identify({**d,name:val})

    def test_raw_preserved_if_marker_present(self):
        raw=b'OASIS43 gate0_probe NEW\r\nBEGIN gate0_probe tick=7\r\nFAIL install.a_present tick=8\r\n'
        self.assertIn('install_marker_present_or_unknown',self.record(raw)['blockers'])
        self.stage='SW'
        with self.assertRaises(ValueError):
            self.command('issue')
        self.assertEqual((self.drive/m.DIR/m.LOG).read_bytes(),raw)

    def test_tampered_copy_or_medium(self):
        self.record(gate())
        self.panel(gate())
        self.stage='SW'
        for p in [self.drive,self.job/'G1-media'/'A',self.job/'G1-media'/'B']:
            exe=p/m.DIR/'gate0_probe.exe'
            saved=exe.read_bytes()
            exe.write_bytes(b'altered')
            with self.assertRaises(ValueError):
                self.command('issue')
            self.assertEqual(exe.read_bytes(),b'altered')
            exe.write_bytes(saved)

    def test_nothing_without_panel_and_utc(self):
        raw=gate()
        self.record(raw)
        self.stage='SW'
        with self.assertRaises(ValueError):
            self.command('issue')
        for b,t in [(raw,'02:00:00'),(raw.replace(b'-540',b'540'),'01:00:00')]:
            with self.assertRaises(ValueError):
                m.observation('G1',b,'2026-01-01 '+t)

    def test_unrelated_screen(self):
        raw=gate(width=1024)
        self.record(raw)
        self.panel(raw)
        self.assertIn('screen_unconfirmed',m.observed(self.job/'install-pre','install-pre')[0]['blockers'])

    def test_stamp_survives_replay_attempt(self):
        self.record(gate())
        self.panel(gate())
        self.stage='SW'
        (self.job/'G1.sealed').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.command('issue')
        self.assertEqual((self.drive/m.DIR/m.LOG).read_bytes(),gate())


    def test_changed_while_ejecting(self):
        self.command('issue')
        self.command('check')
        (self.drive/m.DIR/m.LOG).write_bytes(gate())
        self.command('A')
        with self.assertRaises(OSError):
            self.command('B',lambda:(_ for _ in ()).throw(OSError('changed after B')))
        self.assertFalse((self.job/'G1.sealed').exists())
        self.panel(gate())
        self.stage='SW'
        with self.assertRaises(OSError):
            self.command('issue')

    def test_false_panel_confirmation_does_not_override_other_flags(self):
        raw=gate().replace(b'qpc_hz=32768',b'qpc_hz=0')
        self.record(raw)
        self.panel(raw)
        report,_=m.observed(self.job/'install-pre','install-pre')
        self.assertIn('no_interval_clock',report['blockers'])

    def test_device_swap_between_collections(self):
        self.command('issue')
        self.command('check')
        log=self.drive/m.DIR/m.LOG
        log.write_bytes(gate())
        self.command('A')
        log.write_bytes(gate('G4'))
        with self.assertRaises(ValueError):
            self.command('B')
        self.assertFalse((self.job/'install-pre'/'B').exists())
