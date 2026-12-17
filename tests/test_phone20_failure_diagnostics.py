"""Exercise the isolated PC phone adapter without a phone or USB access."""
import unittest
import io
import json
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from i30_receiver.transport import Device, InterfaceNotReady, Timeout, TransportError
from phone20 import Direct, acquire
from oasis29_phone import (Cycling, ReconnectTrial, observe, p, run_cycles,
                          run_reconnect_pair, trial_and_close)


class PhoneFailureDiagnostics(unittest.TestCase):
    @staticmethod
    def _successful_cycle():
        guest = Mock(timeline=[(0, 'present'), (1, 'hide'), (2, 'restore'), (3, 'present')], trace=[])
        guest.trial.return_value = {'authenticated': True, 'retired': True, 'error': None,
                                    'worker_created': True, 'worker_exited': True, 'usb_failure': None}
        link = Mock(transport='winusb-direct', configuration=1, interface_number=0,
                    input_endpoint=129, output_endpoint=1)
        link.device.address = 62
        link.device.close_status = {'winusb_free': True, 'file_close': True}
        return guest, link

    @staticmethod
    def _shutdown_records():
        return [{'event': name, 'guest_ms': index, 'a': number, 'b': value}
                for index, (name, number, value) in enumerate((
                    ('local_goodbye', 1, 0), ('local_retired', 1, 0), ('projection_exit', 12, 1)))]

    def test_same_cable_pair_preserves_timeout_after_a_verified_close(self):
        first, first_link = self._successful_cycle()
        second, second_link = self._successful_cycle()
        first.shutdown = self._shutdown_records()
        second.shutdown = []
        first.first_out = {'requested': 10, 'succeeded': True}
        second.first_out = {'requested': 10, 'succeeded': False}
        second.trial.return_value.update(authenticated=False, retired=False,
                                         error=('out', 'Timeout', 121))
        backend, output = Mock(), io.StringIO()
        normal = Device('1-1', *p.Samsung, 41, False)
        accessory = Device('1-1', *p.Accessory, 62, False)
        backend.devices.side_effect = [[normal]] + [[accessory]] * 21
        with (patch('oasis29_phone.ReconnectTrial', side_effect=(first, second)),
              patch.object(p, 'acquire', side_effect=(first_link, second_link)) as acquire,
              patch('oasis29_phone.sleep'), redirect_stdout(output)):
            self.assertEqual(run_reconnect_pair(backend, []), 1)
        self.assertEqual([c.args for c in acquire.call_args_list],
                         [(backend, '1-1', True), (backend, '1-1', False)])
        first_link.close.assert_called_once_with()
        second_link.close.assert_called_once_with()
        rows = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertTrue(rows[2]['verified_close'])
        self.assertEqual(rows[3]['aoa_address'], 'same')
        self.assertEqual(rows[-1]['error'], ['out', 'Timeout', 121])
        self.assertEqual(rows[-1]['first_out'], second.first_out)

    def test_retirement_without_a_goodbye_response_does_not_reopen(self):
        first, link = self._successful_cycle()
        first.shutdown = self._shutdown_records()[:2]
        first.first_out = None
        backend, output = Mock(), io.StringIO()
        backend.devices.return_value = [Device('1-1', *p.Samsung, 41, False)]
        with (patch('oasis29_phone.ReconnectTrial', return_value=first),
              patch.object(p, 'acquire', return_value=link) as acquire,
              redirect_stdout(output)):
            self.assertEqual(run_reconnect_pair(backend, []), 1)
        acquire.assert_called_once_with(backend, '1-1', True)
        self.assertFalse(json.loads(output.getvalue().splitlines()[-1])['verified_close'])

    def test_close_recording_reads_only_whitelisted_diagnostic_lines(self):
        guest = ReconnectTrial.__new__(ReconnectTrial)
        guest.elapsed = lambda: 20
        guest.field_size = 0
        guest.shutdown = []
        data = b'1 private_marker 2 3\r\n4 local_goodbye 1 0\r\n6 projection_exit 12 1\r\n'
        guest.cpu = Mock()
        guest.cpu.mem_read.return_value = data
        guest.put = Mock()
        self.assertEqual(guest.WriteFile(guest.log_handle, 10, len(data), 20), 1)
        self.assertEqual([row['event'] for row in guest.shutdown], ['local_goodbye', 'projection_exit'])
        self.assertEqual(guest.field_size, len(data))
        guest.put.assert_called_once_with(20, len(data))

    def test_cycling_trial_keeps_native_bulk_out_failure(self):
        guest = Cycling.__new__(Cycling)
        guest.allocations = guest.transfers = guest.pipes = guest.loaded = guest.handles = {}
        guest.worker = guest.projected = guest.hides = 0
        guest.hashes = guest.trace = guest.timeline = guest.debug = []
        guest.task = None
        guest.peak_bytes = 0
        failure = {'direction': 'out', 'operation': 'bulk write', 'native_error': 121}

        def attach():
            guest.error = ('out', 'Timeout', 121)
            guest.last_failure = failure

        guest.attach = Mock(side_effect=attach)
        _, link = self._successful_cycle()
        backend = Mock()
        backend.devices.return_value = [Device('1-1', *p.Accessory, 62, False)]
        output = io.StringIO()
        with (patch('oasis29_phone.Cycling', return_value=guest),
              patch.object(p, 'acquire', return_value=link),
              patch('oasis29_phone.observe', return_value=False) as observe_mode,
              redirect_stdout(output), self.assertRaises(SystemExit) as exit_result):
            run_cycles(backend, [], resume=True, observe_failed_out=True)
        self.assertEqual(exit_result.exception.code, 1)
        link.close.assert_called_once_with()
        observe_mode.assert_called_once_with(backend, '1-1', 62, after_out_timeout=True)
        self.assertEqual(json.loads(output.getvalue())['usb_failure'], failure)

    def test_failed_native_release_stops_successful_trial_before_next_acquire(self):
        for operation in ('winusb_free', 'file_close'):
            with self.subTest(operation=operation):
                guest, link = self._successful_cycle()
                link.device.close_status[operation] = False
                backend, output = Mock(), io.StringIO()
                with (patch('oasis29_phone.Cycling', return_value=guest),
                      patch.object(p, 'acquire', return_value=link) as acquire,
                      patch('oasis29_phone.observe', return_value=True) as observe_mode,
                      redirect_stdout(output), self.assertRaises(SystemExit) as exit_result):
                    run_cycles(backend, [], resume=True, observe_failed_out=True)
                self.assertEqual(exit_result.exception.code, 1)
                acquire.assert_called_once_with(backend, '1-1', False)
                link.close.assert_called_once_with()
                observe_mode.assert_not_called()
                row = json.loads(output.getvalue())
                self.assertFalse(row['host_close'][operation])
                self.assertTrue(row['host_close_failed'])
                self.assertIsNone(row['error'])

    def test_close_exception_after_out_timeout_preserves_evidence_without_reopening(self):
        guest, link = self._successful_cycle()
        guest.trial.return_value.update(authenticated=False, error=('out', 'Timeout', 121),
                                        usb_failure={'operation': 'bulk write'})
        link.device.close_status = None
        link.close.side_effect = OSError('private close detail')
        backend, output = Mock(), io.StringIO()
        with (patch('oasis29_phone.Cycling', return_value=guest),
              patch.object(p, 'acquire', return_value=link) as acquire,
              patch('oasis29_phone.observe', return_value=True) as observe_mode,
              redirect_stdout(output), self.assertRaises(SystemExit) as exit_result):
            run_cycles(backend, [], resume=True, observe_failed_out=True)
        self.assertEqual(exit_result.exception.code, 1)
        acquire.assert_called_once_with(backend, '1-1', False)
        link.close.assert_called_once_with()
        observe_mode.assert_called_once_with(backend, '1-1', 62, after_out_timeout=True)
        row = json.loads(output.getvalue())
        self.assertEqual(row['error'], ['out', 'Timeout', 121])
        self.assertTrue(row['host_close_failed'])
        self.assertEqual(row['host_close_error_type'], 'OSError')
        self.assertNotIn('private close detail', output.getvalue())

    def test_successful_release_requires_normal_mode_on_the_selected_port_to_continue(self):
        guest, link = self._successful_cycle()
        backend, output = Mock(), io.StringIO()
        backend.devices.side_effect = [
            [Device('1-2', *p.Samsung, 85, False), Device('1-1', *p.Accessory, 62, False)],
            [Device('1-2', *p.Samsung, 85, False), Device('1-1', *p.Samsung, 86, False)],
        ]
        with (patch('oasis29_phone.Cycling', return_value=guest),
              patch.object(p, 'acquire', side_effect=[link, Timeout('second acquisition')]) as acquire,
              patch('oasis29_phone.sleep'), redirect_stdout(output), self.assertRaises(SystemExit)):
            run_cycles(backend, [], resume=True, observe_failed_out=False)
        self.assertEqual(backend.devices.call_count, 2)
        self.assertEqual([entry.args for entry in acquire.call_args_list],
                         [(backend, '1-1', False), (backend, '1-1', True)])
        rows = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertNotIn('host_close_failed', rows[0])
        self.assertEqual([mode for _, mode in rows[1]['post_close']], ['aoa', 'normal'])

    def test_acquisition_timeout_keeps_last_failed_interface_operation(self):
        port = 'private-port'
        accessory = Device(port, *p.Accessory, 62, False)
        for rows, operation, number in (
            (([], []), 'AOA enumeration', None),
            (([accessory], [accessory]), 'WinUsb_Initialize', 6),
            (([accessory], []), 'CreateFileW', 32),
        ):
            with self.subTest(operation=operation):
                backend = Mock()
                backend.devices.side_effect = rows
                backend.open_accessory.side_effect = (
                    InterfaceNotReady('private path', native_error=32, operation='CreateFileW'),
                    InterfaceNotReady('private path', native_error=6, operation='WinUsb_Initialize'),
                )
                with (patch('phone20.monotonic', side_effect=(0, 0, 1, 12)), patch('phone20.sleep'),
                      self.assertRaises(Timeout) as failure):
                    acquire(backend, port, initial=False)
                self.assertEqual(backend.open_accessory.call_count, sum(bool(row) for row in rows))
                self.assertEqual((failure.exception.operation, failure.exception.native_error), (operation, number))
                self.assertEqual(str(failure.exception), 'AOA enumeration timeout')

    def test_failed_acquire_reports_native_operation_without_opening_a_trial(self):
        backend, guest = Mock(), Mock()
        failure = Timeout('private path', native_error=6, operation='WinUsb_Initialize')
        output = io.StringIO()
        with (patch('oasis29_phone.Cycling', return_value=guest),
              patch.object(p, 'acquire', side_effect=failure),
              redirect_stdout(output), self.assertRaises(SystemExit) as result):
            run_cycles(backend, [], resume=True, observe_failed_out=True)
        self.assertEqual(result.exception.code, 1)
        self.assertTrue(result.exception.__suppress_context__)
        self.assertEqual(json.loads(output.getvalue()),
                         {'event': 'host_acquire_failed', 'session': 1,
                          'operation': 'WinUsb_Initialize', 'native_error': 6})
        guest.trial.assert_not_called()
        backend.devices.assert_not_called()

    def test_failed_out_observation_keeps_failed_exit_and_never_reopens(self):
        for enabled, operation, number, observation_error in (
            (True, 'bulk write', 121, None),
            (True, 'bulk write', 121, TransportError('private enumerator error')),
            (False, 'bulk write', 121, None),
            (True, 'bulk write', 31, None),
            (True, 'pipe timeout setup', 121, None),
            (True, None, 121, None),
        ):
            with self.subTest(enabled=enabled, operation=operation, number=number, failed=bool(observation_error)):
                guest = Mock(timeline=[], trace=[])
                error_type = 'TransportError' if operation == 'pipe timeout setup' else 'Timeout'
                guest.trial.return_value = {'authenticated': False, 'error': ('out', error_type, number),
                                            'usb_failure': {'operation': operation}}
                link = Mock(transport='winusb-direct', configuration=1, interface_number=0,
                            input_endpoint=129, output_endpoint=1)
                link.device.address = 62
                link.device.close_status = {'winusb_free': True, 'file_close': True}

                def enumerate_after_close():
                    link.close.assert_called_once()
                    if observation_error:
                        raise observation_error
                    return [Device('1-1', *p.Samsung, 85, False)]

                backend = Mock()
                backend.devices.side_effect = enumerate_after_close
                output = io.StringIO()
                with (patch('oasis29_phone.Cycling', return_value=guest),
                      patch.object(p, 'acquire', return_value=link) as acquire,
                      redirect_stdout(output), self.assertRaises(SystemExit) as exit_result):
                    run_cycles(backend, [], resume=True, observe_failed_out=enabled)
                self.assertEqual(exit_result.exception.code, 1)
                acquire.assert_called_once_with(backend, '1-1', False)
                link.close.assert_called_once()
                rows = [json.loads(line) for line in output.getvalue().splitlines()]
                self.assertEqual(rows[0]['error'], ['out', error_type, number])
                if enabled and operation == 'bulk write' and number == 121:
                    backend.devices.assert_called_once()
                    self.assertEqual(rows[1]['event'], 'post_close_after_out_timeout')
                    if observation_error:
                        self.assertEqual(rows[1]['error_type'], 'TransportError')
                        self.assertNotIn('private', output.getvalue())
                    else:
                        self.assertEqual(rows[1]['post_close'][0][1], 'normal')
                else:
                    backend.devices.assert_not_called()
                    self.assertEqual(len(rows), 1)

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
        device.link.write.side_effect = Timeout('timeout', native_error=121, operation='bulk write')
        device.last_failure = None
        result = device.bulk(1, 0, 0, 0, 12, 0x1000, 0)
        self.assertEqual(result, 0)
        self.assertEqual(device.error, ('out', 'Timeout', 121))
        self.assertEqual(device.last_failure['requested'], 12)
        self.assertEqual(device.last_failure['timeout_ms'], 1500)
        self.assertEqual(device.last_failure['native_error'], 121)
        self.assertEqual(device.last_failure['operation'], 'bulk write')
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
