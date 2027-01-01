"""No handset or private credentials needed to test the R14 desktop boundary."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from oasis_r14_phone import InstalledProbe, MISSING, PAINTED, STOPPED, checked_app
from test_route90 import Status, EVENTS
from oasis90_drive import R14_TEST, PHONE, WAITING, PLANAR, EXTERNAL, PACKED
from check_a011_r14 import PIN, DRIVER


ATTACH = next(msg for msg,key in EVENTS.items() if key=='attach')
TLS = next(msg for msg,key in EVENTS.items() if key=='tls')


class Probe(InstalledProbe, Status):
    park95_enabled = True
    session94 = False
    projection = None

    def __init__(self):
        super().__init__()
        self.phone_port = SimpleNamespace(phone=SimpleNamespace(version_packet=b'reply',closed=False))

    def send(self, data):
        self.uart.output.extend(data)
        self.service_usb_test()


class InstalledR14(TestCase):
    def test_explicit_standby_without_pc_overlays(self):
        self.assertIn(R14_TEST, WAITING & PHONE)
        self.assertNotIn(R14_TEST, PLANAR | EXTERNAL | PACKED)
        self.assertIn('bt-status', WAITING & PLANAR & EXTERNAL & PACKED)

    @patch('oasis_r14_phone.metric')
    @patch('oasis90_fast.metric')
    def test_splits_and_busy(self, base_log, log):
        for case in ('complete','unclaimed','no-reply','closed','projected','new-phone',
                     'no-paint','no-stop','stale','tls','reordered','restart','new-reply',
                     'duplicate','duplicate-split','duplicate-new-reply','duplicate-no-stop',
                     'duplicate-no-paint','duplicate-tls','duplicate-after-paint'):
            guest = Probe()
            guest.send(ATTACH)
            if case == 'no-reply':
                guest.phone_port.phone.version_packet = None
            if case == 'unclaimed':
                guest.phone_port.phone = None
            if case == 'closed':
                guest.phone_port.phone.closed = True
            if case == 'projected':
                guest.projection = object()
            if case == 'reordered':
                guest.send(PAINTED)
            guest.send(MISSING[:-1])
            guest.send(MISSING[-1:])
            if case.startswith('duplicate') and case != 'duplicate-after-paint':
                if case == 'duplicate-new-reply':
                    guest.phone_port.phone.version_packet = bytes(bytearray(b'reply'))
                if case == 'duplicate-tls':
                    guest.send(TLS)
                if case == 'duplicate-split':
                    guest.send(MISSING[:15])
                    guest.send(MISSING[15:])
                else:
                    guest.send(MISSING)
                self.assertIsNone(guest.park95_ticket)
            if case == 'new-phone':
                guest.phone_port.phone = SimpleNamespace(version_packet=b'other',closed=False)
            if case == 'new-reply':
                guest.phone_port.phone.version_packet = bytes(bytearray(b'reply'))
            if case == 'stale':
                guest.send(ATTACH)
            if case == 'tls':
                guest.send(TLS)
            if case not in ('no-paint','reordered','duplicate-no-paint'):
                guest.send(PAINTED)
            if case == 'duplicate-after-paint':
                guest.send(MISSING)
            self.assertIsNone(guest.park95_ticket)
            self.assertTrue(guest.session94)
            if case not in ('no-stop','duplicate-no-stop'):
                guest.send(STOPPED[:12])
                guest.send(STOPPED[12:]+(ATTACH if case=='restart' else b''))
            guest.send(b'.')
            complete = case in ('complete','duplicate','duplicate-split')
            self.assertEqual(guest.park95_ticket is not None, complete, case)
            self.assertEqual(guest.session94,not complete,case)
            if complete:
                guest.send(ATTACH)
                self.assertIsNone(guest.park95_ticket)
                self.assertTrue(guest.session94)

    @patch('oasis_r14_phone.metric')
    @patch('check89_live.chain')
    def test_reject_mixed_profiles(self, load, log):
        files = {str(i): b'' for i in range(124)}
        files[DRIVER] = bytes.fromhex(PIN)
        js = [(None, 'fixture')]*4
        load.return_value = js, files
        self.assertEqual(checked_app(), (js,files))
        load.assert_called_once_with('a011r14-enhanced')
        for bad in (files|{DRIVER:b'other'}, files|{'extra':b''}, {}):
            load.return_value = js, bad
            with self.assertRaises(ValueError):
                checked_app()
        files['/application/navi/i30-aare-client.pem'] = files.pop('0')
        load.return_value = js, files
        with self.assertRaises(ValueError):
            checked_app()
