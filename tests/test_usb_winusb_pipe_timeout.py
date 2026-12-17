import ctypes
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import Mock, call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from i30_receiver.transport import Disconnected, InterfaceNotReady, Timeout, TransportError
from i30_receiver.usb_winusb import (ERROR_DEVICE_NOT_CONNECTED, ERROR_IO_PENDING, ERROR_NO_MORE_ITEMS,
                                     ERROR_SEM_TIMEOUT, WAIT_OBJECT_0, WAIT_TIMEOUT, WinUsbBulkHandle,
                                     _Overlapped, _PipeInformation)


class WinUsbPipeTimeoutTests(unittest.TestCase):
    def setUp(self):
        with patch.object(WinUsbBulkHandle, '_open'):
            self.handle = WinUsbBulkHandle('test', 1, 0x81, 0x01)
        self.handle._closed = False
        self.handle._interface_handle = object()
        self.handle._file_handle = object()
        self.kernel = Mock()
        self.kernel.CreateEventW.return_value = 123
        self.winusb = Mock()
        self.handle._api = Mock(return_value=(self.kernel, self.winusb))

    def test_input_polls_keep_reading_after_timeout_without_resetting_policy(self):
        def read(_handle, _endpoint, buffer, _length, transferred, _overlapped):
            if self.winusb.WinUsb_ReadPipe.call_count == 1:
                return False
            buffer[0] = b'v'
            ctypes.cast(transferred, ctypes.POINTER(ctypes.c_uint32))[0] = 1
            return True

        self.winusb.WinUsb_ReadPipe.side_effect = read
        with patch('ctypes.get_last_error', return_value=ERROR_SEM_TIMEOUT, create=True):
            with self.assertRaises(Timeout) as failed:
                self.handle.read(0x81, 512, timeout=15)
        self.assertEqual(failed.exception.native_error, ERROR_SEM_TIMEOUT)
        self.assertEqual(self.handle.read(0x81, 512, timeout=15), b'v')
        self.winusb.WinUsb_SetPipePolicy.assert_called_once()
        self.assertEqual(self.winusb.WinUsb_ReadPipe.call_count, 2)

    def test_policy_is_per_pipe_and_a_failed_change_can_be_retried(self):
        self.winusb.WinUsb_SetPipePolicy.side_effect = [True, True, False, True]
        self.handle._set_timeout(0x81, 15)
        self.handle._set_timeout(0x01, 15)
        with patch('ctypes.get_last_error', return_value=22, create=True):
            with self.assertRaisesRegex(TransportError, '0x81 at 20 ms') as failed:
                self.handle.read(0x81, 512, timeout=20)
        self.assertEqual(failed.exception.native_error, 22)
        self.winusb.WinUsb_ReadPipe.assert_not_called()
        self.handle._set_timeout(0x81, 15)
        self.handle._set_timeout(0x81, 20)
        self.handle._set_timeout(0x81, 20)
        self.assertEqual(self.winusb.WinUsb_SetPipePolicy.call_count, 4)

    def test_error_121_identifies_the_winusb_operation_that_failed(self):
        self.winusb.WinUsb_SetPipePolicy.side_effect = [False, True]
        self.winusb.WinUsb_WritePipe.return_value = False
        with patch('ctypes.get_last_error', return_value=ERROR_SEM_TIMEOUT, create=True):
            with self.assertRaises(TransportError) as policy:
                self.handle.write(0x01, b'x', timeout=1500)
            self.winusb.WinUsb_WritePipe.assert_not_called()
            with self.assertRaises(Timeout) as transfer:
                self.handle.write(0x01, b'x', timeout=1500)
        self.assertEqual((policy.exception.operation, policy.exception.native_error), ('pipe timeout setup', 121))
        self.assertEqual((transfer.exception.operation, transfer.exception.native_error), ('bulk write', 121))
        self.winusb.WinUsb_WritePipe.assert_called_once()

    def test_pipe_information_matches_winusb_structure(self):
        pipe = _PipeInformation.from_buffer_copy(struct.pack('<IBxHB3x', 2, 0x81, 512, 7))
        self.assertEqual((pipe.PipeType, pipe.PipeId, pipe.MaximumPacketSize, pipe.Interval),
                         (2, 0x81, 512, 7))

    def test_initialize_failure_preserves_native_error_across_file_cleanup(self):
        self.kernel.CreateFileW.return_value = 123
        self.kernel.CloseHandle.return_value = False
        self.winusb.WinUsb_Initialize.return_value = False
        with (patch.object(WinUsbBulkHandle, '_api', self.handle._api),
              patch('ctypes.get_last_error', side_effect=(6, 5), create=True),
              self.assertRaises(InterfaceNotReady) as failure):
            WinUsbBulkHandle('test', 1, 0x81, 0x01)
        self.assertEqual((failure.exception.operation, failure.exception.native_error), ('WinUsb_Initialize', 6))
        self.assertEqual(self.kernel.CloseHandle.call_args.args[0].value, 123)
        self.winusb.WinUsb_Free.assert_not_called()

    def test_open_requires_both_expected_endpoints_to_be_bulk_pipes(self):
        for input_type, output_type in ((2, 2), (3, 2), (2, 1)):
            with self.subTest(input_type=input_type, output_type=output_type):
                self.kernel.reset_mock()
                self.winusb.reset_mock()
                self.kernel.CreateFileW.return_value = 123

                def initialize(_handle, interface):
                    ctypes.cast(interface, ctypes.POINTER(ctypes.c_void_p))[0] = 456
                    return True

                def query(_interface, alternate, index, pipe):
                    self.assertEqual(alternate, 0)
                    fixtures = ((3, 0x82), (input_type, 0x81), (output_type, 0x01))
                    if index == len(fixtures):
                        return False
                    kind, address = fixtures[index]
                    raw = struct.pack('<IBxHB3x', kind, address, 512, 0)
                    ctypes.memmove(pipe, raw, len(raw))
                    return True

                self.winusb.WinUsb_Initialize.side_effect = initialize
                self.winusb.WinUsb_QueryPipe.side_effect = query
                with (patch.object(WinUsbBulkHandle, '_api', self.handle._api),
                      patch('ctypes.get_last_error', return_value=ERROR_NO_MORE_ITEMS, create=True)):
                    if input_type == output_type == 2:
                        handle = WinUsbBulkHandle('test', 1, 0x81, 0x01)
                        self.assertEqual(self.winusb.WinUsb_SetPipePolicy.call_count, 2)
                        self.winusb.WinUsb_Free.assert_not_called()
                        handle.close()
                    else:
                        with self.assertRaisesRegex(InterfaceNotReady, 'unexpected bulk endpoints'):
                            WinUsbBulkHandle('test', 1, 0x81, 0x01)
                        self.winusb.WinUsb_SetPipePolicy.assert_not_called()
                    self.assertEqual(self.winusb.WinUsb_Free.call_args.args[0].value, 456)
                    self.assertEqual(self.kernel.CloseHandle.call_args.args[0].value, 123)
                    self.winusb.WinUsb_Free.assert_called_once()
                    self.kernel.CloseHandle.assert_called_once()

    def test_recovery_resets_only_the_accessor_endpoints_and_flushes_input(self):
        interface = self.handle._interface_handle
        self.handle.reset_bulk_endpoints()
        self.assertEqual(self.winusb.mock_calls, [call.WinUsb_ResetPipe(interface, 0x81),
                                                call.WinUsb_ResetPipe(interface, 0x01),
                                                call.WinUsb_FlushPipe(interface, 0x81)])

    def test_closed_or_uninitialized_bulk_handle_never_calls_native_api(self):
        for closed, interface in ((True, None), (True, object()), (False, None)):
            with self.subTest(closed=closed, interface=interface):
                self.handle._closed = closed
                self.handle._interface_handle = interface
                self.handle._api.reset_mock()
                for operation in (lambda: self.handle.read(0x81, 512),
                                  lambda: self.handle.write(0x01, b'x')):
                    with self.assertRaises(Disconnected):
                        operation()
                self.handle._api.assert_not_called()

    def test_close_records_each_failure_and_still_closes_both_handles(self):
        self.winusb.WinUsb_Free.return_value = False
        self.kernel.CloseHandle.return_value = False
        with patch('ctypes.get_last_error', side_effect=[6, 5], create=True):
            self.handle.close()
        self.assertEqual(self.handle.close_status,
                         {'winusb_free': False, 'winusb_error': 6,
                          'file_close': False, 'file_error': 5})
        self.winusb.WinUsb_Free.assert_called_once()
        self.kernel.CloseHandle.assert_called_once()
        self.handle.close()
        self.assertEqual(self.winusb.WinUsb_Free.call_count, 1)
        self.assertEqual(self.kernel.CloseHandle.call_count, 1)

    def test_close_success_is_recorded_without_native_error(self):
        self.winusb.WinUsb_Free.return_value = True
        self.kernel.CloseHandle.return_value = True
        self.handle.close()
        self.assertEqual(self.handle.close_status,
                         {'winusb_free': True, 'winusb_error': None,
                          'file_close': True, 'file_error': None})

    def test_pending_control_transfer_is_drained_before_closing_event(self):
        for wait, failure, cancel_result, completed in (
                (WAIT_TIMEOUT, Timeout, True, False), (WAIT_TIMEOUT, Timeout, False, True),
                (0xffffffff, TransportError, True, False)):
            with self.subTest(wait=wait, cancel_result=cancel_result):
                self.kernel.reset_mock()
                buffers = []

                def start(_interface, _packet, buffer, _size, _count, condition):
                    buffers.extend((ctypes.addressof(buffer), ctypes.addressof(condition._obj)))
                    return False

                def finish(file, condition, _count, blocking):
                    self.assertIs(file, self.handle._file_handle)
                    self.assertTrue(blocking)
                    self.assertEqual(ctypes.addressof(condition._obj), buffers[1])
                    self.assertEqual(ctypes.cast(condition, ctypes.POINTER(_Overlapped)).contents.hEvent, 123)
                    self.assertEqual(ctypes.string_at(buffers[0], 1), b'x')
                    self.kernel.CloseHandle.assert_not_called()
                    return completed

                self.winusb.WinUsb_ControlTransfer.side_effect = start
                self.kernel.WaitForSingleObject.return_value = wait
                self.kernel.CancelIoEx.return_value = cancel_result
                self.kernel.GetOverlappedResult.side_effect = finish
                with patch('ctypes.get_last_error', side_effect=[ERROR_IO_PENDING, 6] if wait != WAIT_TIMEOUT
                           else [ERROR_IO_PENDING], create=True):
                    with self.assertRaises(failure) as failed:
                        self.handle.control_transfer(0x40, 52, 0, 0, 1, b'x', timeout=4)
                if wait != WAIT_TIMEOUT:
                    self.assertEqual(failed.exception.native_error, 6)
                self.assertEqual([call[0] for call in self.kernel.mock_calls],
                                 ['CreateEventW', 'WaitForSingleObject', 'CancelIoEx',
                                  'GetOverlappedResult', 'CloseHandle'])

    def test_pending_control_disconnect_returns_after_completion_without_cancel(self):
        self.winusb.WinUsb_ControlTransfer.return_value = False
        self.kernel.WaitForSingleObject.return_value = WAIT_OBJECT_0
        self.kernel.GetOverlappedResult.return_value = False
        with patch('ctypes.get_last_error', side_effect=[ERROR_IO_PENDING, ERROR_DEVICE_NOT_CONNECTED], create=True):
            with self.assertRaises(Disconnected) as failed:
                self.handle.control_transfer(0xc0, 51, 0, 0, 2)
        self.assertEqual(failed.exception.native_error, ERROR_DEVICE_NOT_CONNECTED)
        self.kernel.CancelIoEx.assert_not_called()
        self.kernel.CloseHandle.assert_called_once_with(123)


if __name__ == '__main__':
    unittest.main()
