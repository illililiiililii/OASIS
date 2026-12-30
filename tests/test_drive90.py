from pathlib import Path
import unittest
from oasis90_drive import viewport, touch


class Operator(unittest.TestCase):
    def test_launcher_menu(self):
        lines = (Path(__file__).resolve().parents[1] / 'OASIS90.cmd').read_text().splitlines()
        i, = [i for i, line in enumerate(lines) if line.startswith('choice /c 1234Q ')]
        self.assertEqual(lines[i+1:i+7], [
            'if errorlevel 5 exit /b', 'if errorlevel 4 goto pcm', 'if errorlevel 3 goto live',
            'if errorlevel 2 goto basic', 'if errorlevel 1 goto enhanced', 'exit /b 1'])
        for name in ['enhanced', 'basic', 'live', 'bt', 'reference', 'bt-idle', 'bt-pcm', 'bt-legacy', 'bt-fast', 'bt-ready', 'bt-uyvy', 'bt-rows', 'bt-guide', 'bt-status']:
            label, = [line for line in lines if line.startswith(f'if /i "%~1"=="{name}" goto ')]
            target = lines[lines.index(':' + label.split()[-1]) + 1]
            mode = {'bt': 'bt-pcm', 'bt-legacy': 'bt'}.get(name, name)
            self.assertTrue(target.endswith('tools\\oasis90_drive.py ' + mode))

    def test_rear_overlay_is_explicit_and_standby_only(self):
        import os
        from unittest.mock import patch
        from oasis90_drive import EDITIONS,rear_trial
        with patch.dict(os.environ,OASIS_PC52_REAR='674'):
            self.assertEqual([name for name in EDITIONS if rear_trial(name)],['bt-status'])
        with patch.dict(os.environ,OASIS_PC52_REAR=''):
            self.assertFalse(any(map(rear_trial,EDITIONS)))
        lines=(Path(__file__).resolve().parents[1]/'OASIS90.cmd').read_text().splitlines()
        self.assertLess(lines.index('set "OASIS_PC52_REAR="'),lines.index('if /i "%~1"=="bt-rear" goto rear'))
        i=lines.index(':rear')
        self.assertEqual(lines[i+1:i+4],['set "OASIS_PC52_REAR=674"','goto status',':status'])

    def test_media95_is_the_verified_desktop_configuration_only(self):
        import os
        from unittest.mock import patch
        from oasis90_drive import EDITIONS,media_trial,rear_trial,prepare_rear
        env=dict(OASIS_PC52_REAR='media95',OASIS_PC52_GUIDE='ready95',OASIS_PC52_SCAN='',
                 OASIS_PC52_PRESENT='event')
        with patch.dict(os.environ,env):
            self.assertEqual([k for k in EDITIONS if media_trial(k)],['bt-status'])
            self.assertFalse(any(map(rear_trial,EDITIONS)))
            for k,v in zip(env,('674','navi95','worker95',''),strict=True):
                with patch.dict(os.environ,{k:v}):
                    self.assertFalse(any(map(media_trial,EDITIONS)))
        with self.assertRaises(ValueError):
            prepare_rear(None,None,{}, {},None,media=True)
        lines=(Path(__file__).resolve().parents[1]/'OASIS90.cmd').read_text().splitlines()
        i=lines.index(':media95')
        self.assertIn('if /i "%~1"=="bt-media95" goto media95',lines)
        self.assertEqual(lines[i+1:i+3],['set "OASIS_PC52_REAR=media95"','goto queue95'])

    def test_flow_overlay_keeps_existing_qualification(self):
        import os
        from unittest.mock import patch
        from oasis90_drive import EDITIONS,pressure_trial
        from oasis90_fast import driver90
        with patch.dict(os.environ,OASIS_PC52_GUIDE='pressure94'):
            self.assertEqual([name for name in EDITIONS if pressure_trial(name)],['bt-status'])
        with patch.dict(os.environ,OASIS_PC52_GUIDE=''):
            self.assertFalse(any(map(pressure_trial,EDITIONS)))
        for missing in ('carry','prompt','packed','why','external'):
            options=dict.fromkeys(('carry','prompt','packed','why','external'),True)
            options[missing]=False
            with self.assertRaises(ValueError):
                driver90(**options,pressure=True)
        lines=(Path(__file__).resolve().parents[1]/'OASIS90.cmd').read_text().splitlines()
        self.assertLess(lines.index('set "OASIS_PC52_GUIDE="'),lines.index('if /i "%~1"=="bt-flow" goto flow'))
        i=lines.index(':flow')
        self.assertEqual(lines[i+1:i+3],['set "OASIS_PC52_GUIDE=pressure94"','goto status'])

    def test_event_mode_requires_independent_pc52_pressure(self):
        import os
        from unittest.mock import patch
        from oasis90_drive import EDITIONS,present_trial
        with patch.dict(os.environ,OASIS_PC52_PRESENT='event',OASIS_PC52_GUIDE='',OASIS_PC52_REAR=''):
            self.assertFalse(any(map(present_trial,EDITIONS)))
            os.environ['OASIS_PC52_GUIDE']='pressure94'
            self.assertEqual([k for k in EDITIONS if present_trial(k)],['bt-status'])
            os.environ['OASIS_PC52_REAR']='674'
            self.assertFalse(any(map(present_trial,EDITIONS)))
        lines=(Path(__file__).resolve().parents[1]/'OASIS90.cmd').read_text().splitlines()
        self.assertLess(lines.index('set "OASIS_PC52_PRESENT="'),lines.index('if /i "%~1"=="bt-present" goto present'))
        i=lines.index(':present')
        self.assertEqual(lines[i+1:i+4],['set "OASIS_PC52_PRESENT=event"','goto flow',':flow'])

    def test_wave_retry_needs_pressure_and_existing_pc52_route(self):
        import os
        from unittest.mock import patch
        from oasis90_drive import EDITIONS,retry_trial,pressure_trial,present_trial
        from oasis90_fast import driver90
        with patch.dict(os.environ,OASIS_PC52_PRESENT='event',OASIS_PC52_GUIDE='retry94',OASIS_PC52_REAR=''):
            for mode in (retry_trial,pressure_trial,present_trial):
                self.assertEqual([k for k in EDITIONS if mode(k)],['bt-status'])
            os.environ['OASIS_PC52_GUIDE']='pressure94'
            self.assertFalse(any(map(retry_trial,EDITIONS)))
        opts=dict.fromkeys(('pressure','carry','prompt','packed','why','external'),True)
        for missing in opts:
            with self.subTest(missing=missing),self.assertRaises(ValueError):
                driver90(**(opts|{missing:False}),retry=True)
        lines=(Path(__file__).resolve().parents[1]/'OASIS90.cmd').read_text().splitlines()
        i=lines.index(':retry94')
        self.assertIn('if /i "%~1"=="bt-retry94" goto retry94',lines)
        self.assertEqual(lines[i+1:i+4],['set "OASIS_PC52_GUIDE=retry94"','set "OASIS_PC52_PRESENT=event"','goto status'])

    def test_returned96_is_an_explicit_pc_only_choice(self):
        from unittest.mock import patch
        from oasis90_drive import returned_trial,ahead_trial,ring_trial,prime_trial
        from oasis90_fast import driver90
        required=dict.fromkeys(('ahead','ring','combined','prime','navi','ready','retry','pressure','carry','prompt','packed','why','external'),True)
        for name in required:
            with self.subTest(missing=name),self.assertRaises(ValueError):
                driver90(**(required|{name:False}),returned=True)
        lines=(Path(__file__).resolve().parents[1]/'OASIS90.cmd').read_text().splitlines()
        i=lines.index(':returned96')
        self.assertIn('if /i "%~1"=="bt-returned96" goto returned96',lines)
        self.assertEqual(lines[i+1:i+4],['set "OASIS_PC52_GUIDE=returned96"','set "OASIS_PC52_PRESENT=event"','goto status'])
        with patch.dict('os.environ',{'OASIS_PC52_GUIDE':'returned96','OASIS_PC52_PRESENT':'event'},clear=True):
            for fn in (returned_trial,ahead_trial,ring_trial,prime_trial):
                self.assertTrue(fn('bt-status'))
                self.assertFalse(fn('live'))
            for name in ('SCAN','REAR','PRESENT','PLANES'):
                with patch.dict('os.environ',{'OASIS_PC52_'+name:'other'}):
                    self.assertFalse(returned_trial('bt-status'))
                    self.assertFalse(ahead_trial('bt-status'))

    def test_media96_is_single_profile_and_rejects_mixed_settings(self):
        from unittest.mock import patch
        import oasis90_drive as d
        lines=(Path(__file__).resolve().parents[1]/'OASIS90.cmd').read_text().splitlines()
        i=lines.index(':media96')
        self.assertIn('if /i "%~1"=="bt-media96" goto media96',lines)
        self.assertEqual(lines[i+1:i+4],['set "OASIS_PC52_GUIDE=media96"','set "OASIS_PC52_PRESENT=event"','goto status'])
        env={'OASIS_PC52_GUIDE':'media96','OASIS_PC52_PRESENT':'event'}
        with patch.dict('os.environ',env,clear=True):
            for fn in (d.media_trial,d.returned_trial,d.ahead_trial,d.ready_trial):
                self.assertEqual([edition for edition in d.EDITIONS if fn(edition)],['bt-status'])
            for fn in (d.scan_trial,d.rejoin_trial,d.planes_trial,d.rear_trial):
                self.assertFalse(fn('bt-status'))
            for k,v in (('REAR','media95'),('REAR','674'),('PLANES','mf96'),('SCAN','worker95'),
                        ('SCAN','rejoin95'),('PRESENT','')):
                with self.subTest(k=k,v=v),patch.dict('os.environ',{'OASIS_PC52_'+k:v}):
                    self.assertFalse(d.returned_trial('bt-status'))
                    self.assertFalse(d.media_trial('bt-status'))
            with patch.dict('os.environ',{'OASIS_PC52_GUIDE':'returned96','OASIS_PC52_REAR':'media95'}):
                self.assertFalse(d.returned_trial('bt-status'))
                self.assertFalse(d.media_trial('bt-status'))

    def test_ahead96_separate_pc_overlay(self):
        from unittest.mock import patch
        from oasis90_drive import ahead_trial,ring_trial,combined_trial,prime_trial
        from oasis90_fast import driver90
        required=dict.fromkeys(('ring','combined','prime','navi','ready','retry','pressure','carry','prompt','packed','why','external'),True)
        for name in required:
            with self.subTest(missing=name),self.assertRaises(ValueError):
                driver90(**(required|{name:False}),ahead=True)
        lines=(Path(__file__).resolve().parents[1]/'OASIS90.cmd').read_text().splitlines()
        i=lines.index(':ahead96')
        self.assertIn('if /i "%~1"=="bt-ahead96" goto ahead96',lines)
        self.assertEqual(lines[i+1:i+4],['set "OASIS_PC52_GUIDE=ahead96"','set "OASIS_PC52_PRESENT=event"','goto status'])
        with patch.dict('os.environ',{'OASIS_PC52_GUIDE':'ahead96','OASIS_PC52_PRESENT':'event'},clear=True):
            for fn in (ahead_trial,ring_trial,combined_trial,prime_trial):
                self.assertTrue(fn('bt-status'))
                self.assertFalse(fn('live'))
            for name in ('SCAN','REAR','PRESENT'):
                with patch.dict('os.environ',{'OASIS_PC52_'+name:'other'}):
                    self.assertFalse(ahead_trial('bt-status'))

    def test_ring95_requires_the_combined_trial(self):
        from oasis90_fast import driver90,MARK,EVENTS
        required=dict.fromkeys(('combined','prime','navi','ready','retry','pressure','carry','prompt','packed','why','external'),True)
        for name in required:
            with self.subTest(missing=name),self.assertRaises(ValueError):
                driver90(**(required|{name:False}),ring=True)
        self.assertEqual(EVENTS[MARK.search(b'O95 ring waited.').group()],'ring-waited')
        self.assertEqual(EVENTS[MARK.search(b'O95 room H.').group()],'room-header')
        lines=(Path(__file__).resolve().parents[1]/'OASIS90.cmd').read_text().splitlines()
        i=lines.index(':ring95')
        self.assertIn('if /i "%~1"=="bt-ring95" goto ring95',lines)
        self.assertEqual(lines[i+1:i+4],['set "OASIS_PC52_GUIDE=ring95"','set "OASIS_PC52_PRESENT=event"','goto status'])

    def test_combined95_requires_existing_prerequisites(self):
        from oasis90_fast import driver90,MARK,EVENTS
        required=dict.fromkeys(('prime','navi','ready','retry','pressure','carry','prompt','packed','why','external'),True)
        for name in required:
            with self.assertRaises(ValueError):
                driver90(**(required|{name:False}),combined=True)
        event=MARK.search(b'O95 focus combined.')
        self.assertEqual(EVENTS[event.group()],'request-combined')
        lines=(Path(__file__).resolve().parents[1]/'OASIS90.cmd').read_text().splitlines()
        i=lines.index(':combined95')
        self.assertIn('if /i "%~1"=="bt-combined95" goto combined95',lines)
        self.assertEqual(lines[i+1:i+4],['set "OASIS_PC52_GUIDE=combined95"','set "OASIS_PC52_PRESENT=event"','goto status'])

    def test_prime95_is_a_separate_pc52_trial(self):
        import os
        from unittest.mock import patch
        from oasis90_drive import EDITIONS,prime_trial,navi_trial,ready_trial,scan_trial
        from oasis90_fast import driver90
        with patch.dict(os.environ,OASIS_PC52_GUIDE='prime95',OASIS_PC52_SCAN='',
                        OASIS_PC52_PRESENT='event'):
            for mode in (prime_trial,navi_trial,ready_trial):
                self.assertEqual([k for k in EDITIONS if mode(k)],['bt-status'])
            self.assertFalse(any(map(scan_trial,EDITIONS)))
            for name in ('navi95','ready95','retry94',''):
                os.environ['OASIS_PC52_GUIDE']=name
                self.assertFalse(any(map(prime_trial,EDITIONS)))
        required=dict.fromkeys(('navi','ready','retry','pressure','carry','prompt','packed','why','external'),True)
        for key in required:
            with self.subTest(key=key),self.assertRaises(ValueError):
                driver90(**(required|{key:False}),prime=True)
        lines=(Path(__file__).resolve().parents[1]/'OASIS90.cmd').read_text().splitlines()
        i=lines.index(':prime95')
        self.assertIn('if /i "%~1"=="bt-prime95" goto prime95',lines)
        self.assertEqual(lines[i+1:i+4],['set "OASIS_PC52_GUIDE=prime95"','set "OASIS_PC52_PRESENT=event"','goto status'])

    def test_navi95_trial_requires_pc52_and_reports_fixed_request_classes(self):
        import os
        from unittest.mock import patch
        from oasis90_drive import EDITIONS,navi_trial,ready_trial,present_trial,scan_trial
        from oasis90_fast import driver90,EVENTS,MARK
        with patch.dict(os.environ,OASIS_PC52_PRESENT='event',OASIS_PC52_GUIDE='navi95',
                        OASIS_PC52_REAR='',OASIS_PC52_SCAN=''):
            for mode in (navi_trial,ready_trial,present_trial):
                self.assertEqual([k for k in EDITIONS if mode(k)],['bt-status'])
            self.assertFalse(any(map(scan_trial,EDITIONS)))
            for mode in ('ready95','retry94',''):
                os.environ['OASIS_PC52_GUIDE']=mode
                self.assertFalse(any(map(navi_trial,EDITIONS)))
        required=dict.fromkeys(('ready','retry','pressure','carry','prompt','packed','why','external'),True)
        for key in required:
            with self.subTest(key=key),self.assertRaises(ValueError):
                driver90(**(required|{key:False}),navi=True)
        lines=(Path(__file__).resolve().parents[1]/'OASIS90.cmd').read_text().splitlines()
        i=lines.index(':navi95')
        self.assertIn('if /i "%~1"=="bt-navi95" goto navi95',lines)
        self.assertEqual(lines[i+1:i+4],['set "OASIS_PC52_GUIDE=navi95"','set "OASIS_PC52_PRESENT=event"','goto status'])
        labels=['media','transient','navigation','fallback']
        data=''.join(f'O95 focus {tag}.' for tag in labels+['other']).encode()
        self.assertEqual([EVENTS[m.group()] for m in MARK.finditer(data)],['request-'+k for k in labels])

    def test_queue95_isolated_from_priors_and_fixed_failure_markers(self):
        import os
        from unittest.mock import patch
        from oasis90_drive import EDITIONS,ready_trial,retry_trial,pressure_trial,present_trial
        from oasis90_fast import driver90,MARK,EVENTS,TAIL
        with patch.dict(os.environ,OASIS_PC52_PRESENT='event',OASIS_PC52_GUIDE='ready95',OASIS_PC52_REAR=''):
            for mode in (ready_trial,retry_trial,pressure_trial,present_trial):
                self.assertEqual([k for k in EDITIONS if mode(k)],['bt-status'])
            os.environ['OASIS_PC52_GUIDE']='retry94'
            self.assertFalse(any(map(ready_trial,EDITIONS)))
        opts=dict.fromkeys(('retry','pressure','carry','prompt','packed','why','external'),True)
        for missing in opts:
            with self.subTest(missing=missing),self.assertRaises(ValueError):
                driver90(**(opts|{missing:False}),ready=True)
        lines=(Path(__file__).resolve().parents[1]/'OASIS90.cmd').read_text().splitlines()
        i=lines.index(':queue95')
        self.assertIn('if /i "%~1"=="bt-queue95" goto queue95',lines)
        self.assertEqual(lines[i+1:i+4],['set "OASIS_PC52_GUIDE=ready95"','set "OASIS_PC52_PRESENT=event"','goto status'])
        for code,name in zip('TMBNWQC',('tail','mixed','busy','skipped','blocked','depth','capacity'),strict=True):
            data=f'O95 room X. O95 room {code}. O92 guide 6. O92 end D.'.encode()
            at=0
            result=[]
            for end in range(1,len(data)+1):
                for match in MARK.finditer(data,at,end):
                    result.append(EVENTS[match.group()])
                    at=match.end()
                at=max(at,end-TAIL)
            self.assertEqual(result,['room-'+name,'guide-6','end-D'])

    def test_native_and_scaled(self):
        self.assertEqual(viewport(800, 480), (0, 0, 800, 480))
        for size in [(677, 456), (800, 480), (1600, 900), (1001, 981)]:
            x, y, w, h = rect = viewport(*size)
            self.assertEqual(w*3, h*5)
            self.assertEqual(touch(rect, x, y, False), (0, 0))
            self.assertEqual(touch(rect, x+w//2, y+h//2, False), (400, 240))
            for u, v in [(x-1, y), (x, y-1), (x+w, y), (x, y+h)]:
                self.assertIsNone(touch(rect, u, v, False))
            self.assertEqual(touch(rect, x+w+500, y+h+100, True), (799, 479))

    def test_every_native_coordinate(self):
        r = viewport(800, 480)
        for x in range(800):
            for y in (0, 34, 390, 479):
                self.assertEqual(touch(r, x, y, False), (x, y))
        for y in range(480):
            self.assertEqual(touch(r, 142, y, True), (142, y))

    def test_bt_result_requires_open_receiver_and_active_route(self):
        from oasis90_drive import route_caption
        source = 'BT 음악  ·  USB 안내'
        for edition in ('bt-pcm','bt-fast','bt-ready','bt-uyvy','bt-rows','bt-guide','bt-status'):
            for opened in (False,None):
                initial = route_caption(edition,source,opened)
                self.assertEqual(route_caption(edition,source,opened,'recovered'),initial)
            for result in ('signal','quiet','recovered','protected','restore-error','changed'):
                self.assertEqual(route_caption(edition,'USB',True,result),'USB')
                label = route_caption(edition,source,True,result)
                self.assertTrue(label.endswith(' · USB 안내'))
                self.assertNotEqual(label,route_caption(edition,source,True))
        self.assertEqual(route_caption('bt',source,True,'signal'),source)
        self.assertEqual(route_caption('bt-ready',source,True,'quiet'),'BT 신호 없음 · USB 안내')
