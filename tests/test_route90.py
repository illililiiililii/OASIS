import unittest
from queue import SimpleQueue
from types import SimpleNamespace
from time import monotonic
from unittest.mock import patch
from oasis90_fast import Live, EVENTS


class Synthetic:
    def service_usb_test(self):
        pass


class Status(Live, Synthetic):
    def __init__(self):
        self.messages = SimpleQueue()
        self.uart = SimpleNamespace(output=bytearray())
        self.boot_started = monotonic()

    def clock_ticks(self):
        return 0


class Route(unittest.TestCase):
    @patch('oasis90_fast.metric')
    def test_manual_reconnect_preserves_ce_owner_until_release(self,log):
        from view_gd13my import WindowedRun
        from unittest.mock import Mock
        class Desktop(Status,WindowedRun):
            session94=False
        guest=Desktop()
        guest.phone_port=Mock()
        guest.controls=SimpleQueue()
        guest.projection=None
        def click(*keys):
            guest.controls.put('usb')
            for key in keys:
                buf,=[k for k,v in EVENTS.items() if v==key]
                guest.uart.output.extend(buf)
            self.assertTrue(guest.service_panel())
        click('attach')
        click('tls','auth','frame','yield')
        click('resume','read','goodbye')
        click('cleanup','attach')
        guest.phone_port.reconnect.assert_not_called()
        click('version-failed')
        self.assertEqual(guest.phone_port.reconnect.call_count,1)
        with patch.object(guest,'service_usb_test',side_effect=lambda:setattr(guest,'usb_recovery_attempts',1)):
            click()
        self.assertEqual(guest.phone_port.reconnect.call_count,1)
        guest.projection=SimpleNamespace(running=True)
        click()
        self.assertEqual(guest.phone_port.reconnect.call_count,1)
        flags=[v for k,v in (guest.messages.get_nowait() for _ in range(guest.messages.qsize()))
               if k=='usb_session94']
        self.assertEqual(flags,[True,False,True,False])

    @patch('oasis90_fast.metric')
    def test_missing_map_hint_requires_same_parked_session(self,log):
        from oasis90_fast import MapReturn93
        run=Status()
        run.map_return93=MapReturn93(run.messages)
        def observe(*keys):
            for key in keys:
                label,=[k for k,v in EVENTS.items() if v==key]
                for byte in label:
                    run.uart.output.append(byte)
                    run.service_usb_test()
            return [v for k,v in (run.messages.get_nowait() for _ in range(run.messages.qsize()))
                    if k=='map_return93']
        self.assertEqual(observe('map-owner','map-blocked','yield','map-owner','map-blocked'),[])
        prefix=('map-park','yield','map-owner')
        for end in ('attach','release','goodbye','cleanup','resume','end-D','map-left','map-child'):
            self.assertEqual(observe(*prefix,end,'map-blocked'),[])
        self.assertEqual(observe(*prefix,'map-blocked','map-blocked','map-owner'),[True])
        self.assertEqual(observe('map-resuming','resume','map-blocked'),[False])
        self.assertEqual(observe(*prefix,'map-blocked','release','cleanup'),[True,False])
        self.assertFalse(any(key.startswith('map-') for key in run.counts90))

    @patch('oasis90_fast.metric')
    def test_fragmented_partial_and_repeated_serial(self, log):
        for mode in ('bt', 'usb'):
            run = Status()
            keys = ('attach', 'tls', 'request', mode, 'auth', 'frame', 'yield', 'resume', 'release')
            for key in keys:
                buf, = [k for k, v in EVENTS.items() if v == key]
                for byte in b'no raw payload\n' + buf:
                    run.uart.output.append(byte)
                    run.service_usb_test()
                    run.service_usb_test()
            self.assertEqual(dict(run.counts90), dict.fromkeys(keys, 1))
            msgs = [run.messages.get_nowait() for i in range(run.messages.qsize())]
            self.assertEqual([v for k, v in msgs if k == 'projection_active'], [True, False, True, False])
            self.assertIn('BT' if mode == 'bt' else 'USB', msgs[0][1])
            self.assertNotIn('no raw payload', str(log.call_args_list))

    @patch('oasis90_fast.metric')
    def test_failure_does_not_authenticate_or_reconnect(self, log):
        run = Status()
        run.uart.output.extend(b'i30 CE service discovery incomplete.\r\n'
                               b'i30 CE TLS USB read interrupted while waiting for the phone.')
        run.service_usb_test()
        self.assertEqual(dict(run.counts90), {'incomplete': 1, 'read': 1})
        self.assertEqual(run.messages.get_nowait(), ('projection_active', False))
        self.assertIn('서비스', run.messages.get_nowait()[1])
        self.assertEqual(run.messages.get_nowait(), ('projection_active', False))
        self.assertIn('USB', run.messages.get_nowait()[1])

    @patch('oasis90_fast.metric')
    def test_reason_survives_teardown(self, log):
        for sequence, expected in [
            (('receive', 'release'), '데이터 수신 중단'),
            (('output', 'receive', 'release'), '출력 처리 중단'),
            (('read', 'rejected', 'release'), 'USB 응답 중단'),
            (('incomplete', 'release'), '서비스 응답 중단'),
            (('rejected', 'release'), 'TLS 연결 거절'),
            (('goodbye', 'release'), '종료 응답 확인'),
            (('release',), '영상 종료'),
        ]:
            with self.subTest(sequence=sequence):
                run = Status()
                for key in sequence:
                    buf, = [k for k, v in EVENTS.items() if v == key]
                    run.uart.output.extend(buf + b'\r\n')
                    run.service_usb_test()
                msgs = [run.messages.get_nowait() for _ in range(run.messages.qsize())]
                self.assertEqual([v for k, v in msgs if k == 'projection_active'][-1], False)
                notes = [v for k, v in msgs if k == 'fault']
                self.assertEqual(len(notes), 1)
                self.assertIn(expected, notes[0])
                self.assertFalse(run.counts90['auth'])

    @patch('oasis90_fast.metric')
    def test_reconnect_drops_previous_failure(self, log):
        run = Status()
        by_event = {v: k for k, v in EVENTS.items()}
        run.uart.output.extend(b'\r\n'.join(by_event[name] for name in
                               ('receive', 'release', 'attach', 'tls', 'bt', 'auth', 'frame', 'release')))
        run.service_usb_test()
        msgs = [run.messages.get_nowait() for _ in range(run.messages.qsize())]
        self.assertEqual([v for k, v in msgs if k == 'projection_active'], [False, True, False])
        notes = [v for k, v in msgs if k == 'fault']
        self.assertEqual(len(notes), 4)
        for want, got in zip(('수신 중단', '새 AA 연결', '연결 완료', '영상 종료'), notes, strict=True):
            self.assertIn(want, got)

    @patch('oasis90_fast.metric')
    def test_external_is_not_a_playback_confirmation(self, log):
        by_event = {v: k for k, v in EVENTS.items()}
        run = Status()
        for key in ('attach', 'bt', 'external', 'auth', 'focus-release',
                    'frame', 'focus-granted', 'focus-release', 'focus-denied'):
            run.uart.output.extend(by_event[key])
            run.service_usb_test()
        msgs = [run.messages.get_nowait() for _ in range(run.messages.qsize())]
        self.assertEqual([v for k,v in msgs if k == 'route'][-1], 'BT 음악  ·  USB 안내')
        self.assertEqual([v for k,v in msgs if k == 'projection_active'], [True])
        self.assertEqual(run.counts90['focus-release'], 2)
        self.assertEqual(run.counts90['focus-granted'], 1)
        self.assertEqual(run.counts90['focus-denied'], 1)
        self.assertNotIn('음악 재생 중', str(msgs))

    def test_comparison_builds_cannot_be_combined(self):
        from pathlib import Path
        import build_sw88
        from oasis90_fast import driver90
        with self.assertRaisesRegex(ValueError, 'separate comparison'):
            driver90(idle=True, external=True)
        with patch.object(build_sw88.b, 'compile_test') as compile_test:
            for flags in ({}, {'_bt90': True, '_idle90': True},
                          {'_bt90': True, '_bench89': Path('trial')},
                          {'_bt90': True, '_flow89': True}):
                with self.subTest(flags=flags), self.assertRaisesRegex(ValueError, 'independent PC BT|separate enrolled'):
                    build_sw88.main(_external91=True, **flags)
            compile_test.assert_not_called()

    @patch('oasis90_fast.metric')
    def test_graceful_teardown_restores_stock_contact_length(self, log):
        from oasis90_input import TouchQueue
        by_event = {v:k for k,v in EVENTS.items()}
        for ending in (('cleanup',), ('goodbye','cleanup'), ('receive','cleanup','release')):
            run = Status()
            for key in ('attach','bt','external','auth','frame', *ending):
                for byte in by_event[key] + b'\r\n':
                    run.uart.output.append(byte)
                    run.service_usb_test()
            msgs = [run.messages.get_nowait() for _ in range(run.messages.qsize())]
            active = [v for k,v in msgs if k=='projection_active']
            self.assertTrue(active[0])
            self.assertFalse(active[-1])
            q = TouchQueue()
            q.press((142,34),active[-1])
            self.assertEqual(q.qsize(),6)
            self.assertEqual([v for k,v in msgs if k=='route'][-1], 'AA 대기')
            self.assertEqual(run.counts90['cleanup'], 1)
            self.assertEqual(run.counts90['release'], int('receive' in ending))
            if 'receive' in ending:
                self.assertIn('데이터 수신 중단', [v for k,v in msgs if k=='fault'][-1])

    @patch('oasis90_fast.metric')
    def test_no_stale_cleanup_on_reattach_in_same_poll(self, log):
        by_event = {v:k for k,v in EVENTS.items()}
        run = Status()
        run.uart.output.extend(b'\r\n'.join(by_event[k] for k in
            ('frame','cleanup','attach','bt','external','auth','frame')))
        run.service_usb_test()
        msgs = [run.messages.get_nowait() for _ in range(run.messages.qsize())]
        self.assertEqual([v for k,v in msgs if k=='projection_active'], [True,False,True])
        self.assertEqual([v for k,v in msgs if k=='route'][-1], 'BT 음악  ·  USB 안내')
        self.assertNotIn(('usb','Android Auto 종료  ·  순정 조작'), msgs)

    @patch('oasis90_fast.metric')
    def test_transient_errors_and_software_pictures(self, log):
        by_event = {v:k for k,v in EVENTS.items()}
        for detail, text in [('read-timeout','수신 시간'), ('write-timeout','전송 시간'),
                             ('submit','요청 실패'), ('retire','정리 실패'), ('transfer','전송 오류')]:
            run = Status()
            run.uart.output.extend(by_event[detail])
            run.service_usb_test()
            self.assertTrue(run.messages.empty())
            run.uart.output.extend(by_event['receive']+by_event['cleanup']+by_event['release'])
            run.service_usb_test()
            self.assertIn(text,run.messages.get_nowait()[1])
        run = Status()
        log.reset_mock()
        for byte in by_event['transfer']+b'12345678\r\n'+(by_event['sw-picture']+b'\r\n')*17:
            run.uart.output.append(byte)
            run.service_usb_test()
        self.assertEqual(run.counts90['sw-picture'],17)
        self.assertEqual(log.call_count,1)
        self.assertTrue(run.messages.empty())
        run.uart.output.extend(by_event['receive'])
        run.service_usb_test()
        self.assertIn('데이터 수신 중단',run.messages.get_nowait()[1])

    def test_refresh_command_is_scoped_and_closed_pipe_safe(self):
        from io import BytesIO
        from oasis90_fast import refresh_bt91
        pipe = BytesIO()
        proc = SimpleNamespace(stdin=pipe, poll=lambda: None)
        self.assertTrue(refresh_bt91(proc))
        self.assertEqual(pipe.getvalue(), b'R')
        proc.poll = lambda: 0
        self.assertFalse(refresh_bt91(proc))
        self.assertEqual(pipe.getvalue(), b'R')
        proc.poll = lambda: None
        pipe.close()
        self.assertFalse(refresh_bt91(proc))

    def test_closed_receiver_request_preserves_live_stream(self):
        from io import BytesIO
        from types import SimpleNamespace
        from oasis90_fast import refresh_bt91
        proc=SimpleNamespace(stdin=BytesIO(),poll=lambda:None)
        self.assertTrue(refresh_bt91(proc,closed=True))
        self.assertFalse(refresh_bt91(proc,closed=True,sound=True))
        self.assertEqual(proc.stdin.getvalue(),b'C')
        proc.poll=lambda:0
        self.assertFalse(refresh_bt91(proc,closed=True))
        self.assertEqual(proc.stdin.getvalue(),b'C')

    @patch('oasis90_fast.metric')
    def test_version_wait_is_provisional_and_preserves_first_timeout(self, log):
        events = {value:key for key,value in EVENTS.items()}

        def notes(seq):
            run = Status()
            for event in seq:
                run.uart.output.extend(events[event]+b'\r\n')
                run.service_usb_test()
            msgs = [run.messages.get_nowait() for _ in range(run.messages.qsize())]
            return [v for k,v in msgs if k == 'fault']

        stall = ('attach', 'read-timeout', 'submit', 'read-timeout', 'submit')
        pending = notes(stall)
        self.assertEqual(len(pending), 1)
        self.assertIn('지연', pending[0])
        self.assertNotIn('TLS', pending[0])
        self.assertIn('수신 시간 초과', notes((*stall, 'release'))[-1])
        version = notes((*stall, 'version-timeout', 'version-failed', 'release'))
        self.assertIn('버전 응답 지연', version[-2])
        self.assertIn('버전 응답 없음', version[-1])
        self.assertNotIn('TLS', str(version))
        recovery = notes((*stall, 'tls', 'request', 'auth', 'frame', 'read-timeout', 'submit'))
        self.assertIn('응답 확인', recovery[-2])
        self.assertIn('연결 완료', recovery[-1])
        self.assertNotIn('실패', str(recovery))

    @patch('oasis90_fast.metric')
    def test_categorized_ends_keep_first_failure_and_never_reopen(self,log):
        from oasis90_fast import EXIT92
        markers = {v:k for k,v in EVENTS.items()}
        self.assertEqual(set(EXIT92),{'end-'+f'{i:X}' for i in range(1,14)})
        for cause,note in EXIT92.items():
            run=Status()
            for event in ('attach','auth','frame',cause,'cleanup','release'):
                for octet in markers[event]+b'\r\n':
                    run.uart.output.append(octet)
                    run.service_usb_test()
                    run.service_usb_test()
            self.assertEqual(run.counts90[cause],1)
            self.assertEqual(run.counts90['attach'],1)
            messages=[run.messages.get_nowait() for _ in range(run.messages.qsize())]
            self.assertEqual([v for k,v in messages if k=='fault'][-1],note)
            self.assertFalse([v for k,v in messages if k=='projection_active'][-1])
        run=Status()
        for event in ('attach','frame','read-timeout','receive','end-1','cleanup','release'):
            run.uart.output.extend(markers[event])
            run.service_usb_test()
        notes=[run.messages.get_nowait() for _ in range(run.messages.qsize())]
        self.assertIn('수신 시간 초과',[s for k,s in notes if k=='fault'][-1])

    @patch('oasis90_fast.metric')
    def test_unknown_or_incomplete_diagnostic_is_not_a_category(self,log):
        run=Status()
        run.uart.output.extend(b'O92 end E. O92 end 2I O92 end A')
        run.service_usb_test()
        log.assert_not_called()
        self.assertTrue(run.messages.empty())

    @patch('oasis90_fast.metric')
    def test_guide_state_is_scoped_to_following_end_d(self,log):
        from oasis90_fast import PROMPT_STATE92,EXIT92
        markers={v:k for k,v in EVENTS.items()}
        for event,meaning in PROMPT_STATE92.items():
            run=Status()
            for octet in markers[event]:
                run.uart.output.append(octet)
                run.service_usb_test()
            self.assertTrue(run.messages.empty())
            for item in ('end-D','cleanup','release','attach','end-D'):
                run.uart.output.extend(markers[item])
                run.service_usb_test()
            notes=[run.messages.get_nowait() for _ in range(run.messages.qsize())]
            faults=[s for k,s in notes if k=='fault']
            self.assertEqual(faults[0],EXIT92['end-D']+'  ·  '+meaning)
            self.assertEqual(faults[-1],EXIT92['end-D'])
            self.assertEqual(run.counts90[event],1)
        run=Status()
        run.uart.output.extend(b'O92 guide 0. O92 guide 9. O92 guide 60.')
        run.service_usb_test()
        self.assertTrue(run.messages.empty())
        self.assertFalse(run.counts90)

    def test_exit_build_scope(self):
        import build_sw88
        from oasis90_fast import driver90
        for args in ({},{'_bt90':True},{'_bt90':True,'_idle90':True}):
            with self.assertRaises(ValueError):
                build_sw88.main(_why92=True,**args)
        with self.assertRaises(ValueError):
            driver90(why=True)
        with self.assertRaises(ValueError):
            driver90(why=True,external=True,idle=True)
        with self.assertRaises(ValueError):
            driver90(prompt=True,why=True,external=True)
        with self.assertRaises(ValueError):
            build_sw88.main(_prompt92=True,_why92=True,_external91=True,_bt90=True)
