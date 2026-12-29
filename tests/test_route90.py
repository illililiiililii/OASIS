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
