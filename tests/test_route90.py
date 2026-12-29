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
