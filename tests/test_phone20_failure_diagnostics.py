"""Exercise the isolated PC phone adapter without a phone or USB access."""
import unittest
import io
import json
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from i30_receiver.transport import Device, Timeout
from phone20 import Direct
from oasis29_phone import observe, p, trial_and_close


class PhoneFailureDiagnostics(unittest.TestCase):
    def test_observation_separates_mode_and_address_without_printing_address(self):
        port = 'private-port'
        backend = Mock()
        backend.devices.side_effect = [
            [Device(port, *p.Accessory, 62, False)],
            [Device(port, *p.Accessory, 87, False)],
            [],
            [Device(port, *p.Accessory, None, False)],
            [Device(port, *p.Samsung, 90, False)],
        ]
        output = io.StringIO()
        with patch('oasis29_phone.sleep'), patch('oasis29_phone.monotonic', return_value=0), redirect_stdout(output):
            self.assertTrue(observe(backend, port, 62))
        event = json.loads(output.getvalue())
        self.assertEqual([mode for _, mode in event['post_close']],
                         ['aoa', 'absent', 'aoa', 'normal'])
        self.assertEqual([state for _, state in event['aoa_address']],
                         ['same', 'different', 'unavailable'])
        for identifier in (port, 62, 87, 90):
            self.assertNotIn(str(identifier), output.getvalue())

    def test_out_timeout_records_size_and_error_without_payload(self):
        device = Direct.__new__(Direct)
        device.cpu = Mock()
        device.cpu.mem_read.return_value = b'private-data'
        device.link = Mock()
        device.link.write.side_effect = Timeout('timeout', native_error=121)
        device.last_failure = None
        result = device.bulk(1, 0, 0, 0, 12, 0x1000, 0)
        self.assertEqual(result, 0)
        self.assertEqual(device.error, ('out', 'Timeout', 121))
        self.assertEqual(device.last_failure['requested'], 12)
        self.assertEqual(device.last_failure['timeout_ms'], 1500)
        self.assertEqual(device.last_failure['native_error'], 121)
        self.assertGreaterEqual(device.last_failure['wall_ms'], 0)
        self.assertNotIn('private-data', repr(device.last_failure))

    def test_trial_exception_still_reports_handle_release(self):
        guest = Mock()
        guest.trial.side_effect = ValueError('private payload must not be printed')
        link = Mock()
        link.device.close_status = {'winusb_free': True, 'file_close': True}
        output = io.StringIO()
        with redirect_stdout(output), self.assertRaises(ValueError):
            trial_and_close(guest, link)
        link.close.assert_called_once()
        event = json.loads(output.getvalue())
        self.assertEqual(event['event'], 'host_close_after_trial_exception')
        self.assertEqual(event['host_close']['winusb_free'], True)
        self.assertNotIn('private payload', output.getvalue())

    def test_success_includes_close_status(self):
        guest = Mock()
        guest.trial.return_value = {'authenticated': False}
        link = Mock()
        link.device.close_status = {'winusb_free': False, 'winusb_error': 6}
        result = trial_and_close(guest, link)
        self.assertFalse(result['host_close']['winusb_free'])
        self.assertEqual(result['host_close']['winusb_error'], 6)
        link.close.assert_called_once()

    def test_close_failure_does_not_hide_trial_failure(self):
        guest = Mock()
        guest.trial.side_effect = ValueError('trial private')
        link = Mock()
        link.device.close_status = None
        link.close.side_effect = OSError('close private')
        output = io.StringIO()
        with redirect_stdout(output), self.assertRaisesRegex(ValueError, 'trial private') as error:
            trial_and_close(guest, link)
        self.assertIsInstance(error.exception.__cause__, OSError)
        self.assertEqual(json.loads(output.getvalue())['close_error_type'], 'OSError')
        self.assertNotIn('private', output.getvalue())
        link.close.assert_called_once()


if __name__ == '__main__':
    unittest.main()
