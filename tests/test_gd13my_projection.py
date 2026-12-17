from concurrent.futures import wait as wait_for_futures
from pathlib import Path
from queue import SimpleQueue
import sys
from tempfile import TemporaryDirectory
from threading import Event, Thread
import unittest
from unittest.mock import Mock, call, patch
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))

from gd13my_projection import Projection, ProjectionSurface
from gd13my_musb import UsbTransferError, UsbTransferPending
from gd13my_usb_pc import PhonePort, VERSION_REQUEST
from view_gd13my import WindowedRun
from i30_receiver.audio import AudioMixer, Microphone
from i30_receiver.cli import openssl_path
from i30_receiver.mock import (ACCESSORY, MockCapture, MockPlayback, MockUsb, PORT, VirtualClock,
                               mock_client, synthetic_h264, test_identity)
from i30_receiver.platform import Platform
from i30_receiver.session import SessionManager
from i30_receiver.transport import (AccessoryIdentity, AoaTransport, ConnectionCancelled, Device, InterfaceNotReady,
                                    Timeout, TransportError, request_aoa)
from i30_receiver.usb_pc import PyUsb, _has_adb_interface, _usb_error_detail
from i30_receiver.usb_winusb import SAMSUNG_AOA_INTERFACE_GUID, open_aoa_bulk_handle

try:
    import av
except ImportError:
    av = None

VERSION_RESPONSE = bytes.fromhex('000300080002000100070000')


class _FakeEndpoint:
    def __init__(self, address, attributes=2, max_packet=512):
        self.bEndpointAddress = address
        self.bmAttributes = attributes
        self.wMaxPacketSize = max_packet


class _FakeInterface(list):
    def __init__(self, number, interface_class, subclass, protocol, endpoints=None, alternate=0):
        super().__init__(endpoints if endpoints is not None else [_FakeEndpoint(0x81), _FakeEndpoint(0x01)])
        self.bInterfaceNumber = number
        self.bAlternateSetting = alternate
        self.bInterfaceClass = interface_class
        self.bInterfaceSubClass = subclass
        self.bInterfaceProtocol = protocol


class _FakeConfiguration(list):
    bConfigurationValue = 1

    def __getitem__(self, key):
        if isinstance(key, tuple):
            number, alternate = key
            for interface in self:
                if (interface.bInterfaceNumber, interface.bAlternateSetting) == (number, alternate):
                    return interface
            raise KeyError(key)
        return super().__getitem__(key)


class UsbPcDiagnosticsTests(unittest.TestCase):
    def _pending_control_backend(self):
        import usb.core

        backend = PyUsb.__new__(PyUsb)
        backend.core, backend.util = usb.core, Mock()
        other_device = Device('1-3', 0x04e8, 0x6860, 5)
        old_device = Device('1-2', 0x04e8, 0x6860, 6)
        old, other = Mock(name='old'), Mock(name='other')
        backend.control_handles = {other_device: (other, True), old_device: (old, False)}
        backend.inventory = {}
        backend.util.dispose_resources.side_effect = usb.core.USBError('busy', -6, 16)
        with self.assertRaises(TransportError):
            backend.release_control(old_device)
        backend.util.dispose_resources.reset_mock()
        return backend, old_device, old, other_device, other

    def test_new_control_address_blocks_on_pending_release_and_preserves_other_port(self):
        backend, old_device, old, other_device, other = self._pending_control_backend()
        device = Device('1-2', 0x04e8, 0x6860, 8)
        raw = Mock(bDeviceClass=0)
        raw.get_active_configuration.return_value = []
        raw.ctrl_transfer.return_value = b'\x02\x00'
        backend.inventory = {device: raw}

        for _ in range(2):
            with self.assertRaises(ConnectionCancelled):
                request_aoa(backend, device, AccessoryIdentity(), stop_requested=lambda: True)
        backend.util.dispose_resources.assert_not_called()
        with self.assertRaisesRegex(TransportError, 'libusb=-6'):
            request_aoa(backend, device, AccessoryIdentity())
        raw.get_active_configuration.assert_not_called()
        raw.ctrl_transfer.assert_not_called()
        self.assertEqual(backend.control_handles[old_device], (old, True))

        backend.util.dispose_resources.side_effect = None
        stops = iter((False, True))
        with self.assertRaises(ConnectionCancelled):
            request_aoa(backend, device, AccessoryIdentity(), stop_requested=lambda: next(stops))
        raw.ctrl_transfer.assert_called_once_with(0xc0, 51, 0, 0, 2, timeout=1000)
        self.assertEqual(backend.util.dispose_resources.call_args_list, [call(old), call(old), call(raw)])
        self.assertEqual(backend.control_handles, {other_device: (other, True)})

    def test_bridge_gates_accessory_handoff_until_pending_control_is_removed(self):
        backend, old_device, old, other_device, other = self._pending_control_backend()
        device = Device('1-2', 0x18d1, 0x2d00, 8)
        raw = Mock(address=8, bDeviceClass=0, speed=3, bMaxPacketSize0=64)
        raw.get_active_configuration.return_value = _FakeConfiguration([_FakeInterface(0, 0xff, 0xff, 0)])
        backend.inventory = {device: raw}
        backend.devices = Mock(return_value=[device])

        with self.assertRaisesRegex(TransportError, 'libusb=-6'):
            backend.open_accessory(device)
        raw.get_active_configuration.assert_not_called()
        backend.util.claim_interface.assert_not_called()

        with (patch('gd13my_usb_pc.PyUsb', return_value=backend),
              patch('gd13my_usb_pc.monotonic', return_value=10) as clock):
            port = PhonePort(device.port, 'unused', Mock())
            self.assertFalse(port.poll())
            self.assertFalse(port.controller.connected)
            self.assertIsNone(port.take_projection_link())
            raw.get_active_configuration.assert_not_called()
            backend.util.claim_interface.assert_not_called()
            self.assertEqual(backend.control_handles[old_device], (old, True))

            backend.util.dispose_resources.side_effect = backend.core.USBError('removed', -4, 19)
            clock.return_value = 11
            self.assertTrue(port.poll())
            backend.util.claim_interface.assert_called_once_with(raw, 0)
            self.assertTrue(port.controller.connected)
            link = port.link
            port.version_packet = VERSION_RESPONSE
            self.assertEqual(port.take_projection_link(), (link, VERSION_RESPONSE))
            self.assertIsNone(port.take_projection_link())
            self.assertEqual(backend.util.dispose_resources.call_args_list, [call(old)] * 3)
            self.assertEqual(backend.control_handles, {other_device: (other, True)})
            backend.util.dispose_resources.side_effect = None
            link.close()

    def test_shutdown_reports_pending_release_failure_and_retries_without_inventory(self):
        backend, old_device, old, other_device, other = self._pending_control_backend()
        backend.inventory = {Device('1-2', 0x18d1, 0x2d00, 8): Mock()}
        with patch('gd13my_usb_pc.PyUsb', return_value=backend):
            trace = Mock()
            port = PhonePort('1-2', 'unused', Mock(), trace)

        for _ in range(2):
            with self.assertRaisesRegex(OSError, 'libusb=-6') as failure:
                port.shutdown()
            self.assertIsInstance(failure.exception.__cause__, TransportError)
            self.assertEqual(port.next_poll, float('inf'))
            self.assertFalse(backend.inventory)
            self.assertEqual(backend.control_handles[old_device], (old, True))
        trace.assert_not_called()

        backend.util.dispose_resources.side_effect = None
        port.shutdown()
        port.shutdown()
        self.assertEqual(backend.util.dispose_resources.call_args_list, [call(old)] * 3)
        self.assertEqual(backend.control_handles, {other_device: (other, True)})

    def test_shutdown_releases_control_after_virtual_detach_failure_and_keeps_primary_error(self):
        for release_fails in (False, True):
            with self.subTest(release_fails=release_fails):
                backend, old_device, old, other_device, other = self._pending_control_backend()
                if not release_fails:
                    backend.util.dispose_resources.side_effect = None
                with patch('gd13my_usb_pc.PyUsb', return_value=backend):
                    port = PhonePort('1-2', 'unused', Mock(), Mock())
                link = port.link = Mock()
                port.raw = link.device
                detach_error = OSError('virtual detach failed')
                port.controller.set_cable = Mock(side_effect=detach_error)
                order = Mock()
                order.attach_mock(link.close, 'data_close')
                order.attach_mock(backend.util.dispose_resources, 'control_close')

                with self.assertRaises(OSError) as failure:
                    port.shutdown()

                self.assertIs(failure.exception, detach_error)
                self.assertEqual(order.mock_calls, [call.data_close(), call.control_close(old)])
                self.assertIsNone(port.retiring_handles)
                self.assertEqual(backend.control_handles[other_device], (other, True))
                self.assertEqual(old_device in backend.control_handles, release_fails)
                if release_fails:
                    self.assertIn('libusb=-6', failure.exception.__notes__[0])
                port.trace.assert_not_called()

    def test_shutdown_defers_control_until_reader_and_data_close_are_complete(self):
        backend, old_device, old, other_device, other = self._pending_control_backend()
        backend.util.dispose_resources.side_effect = None
        with patch('gd13my_usb_pc.PyUsb', return_value=backend):
            port = PhonePort('1-2', 'unused', Mock())
        link = port.link = Mock()
        port.raw = link.device
        port.reset = Mock(side_effect=[OSError('reader drain failed'), None, None])
        link.close.side_effect = [OSError('data close failed'), None]

        for error in ('reader drain failed', 'data close failed'):
            with self.assertRaisesRegex(OSError, error):
                port.shutdown()
            self.assertEqual(port.retiring_handles, (link.device, link))
            backend.util.dispose_resources.assert_not_called()
            self.assertEqual(backend.control_handles[old_device], (old, True))
        port.shutdown()
        self.assertIsNone(port.retiring_handles)
        self.assertEqual(link.close.call_count, 2)
        backend.util.dispose_resources.assert_called_once_with(old)
        self.assertEqual(backend.control_handles, {other_device: (other, True)})

    def test_shutdown_retries_only_the_unreleased_data_or_raw_handle(self):
        for link_fails in (False, True):
            with self.subTest(link_fails=link_fails):
                backend = Mock(inventory={})
                with patch('gd13my_usb_pc.PyUsb', return_value=backend):
                    port = PhonePort('1-2', 'unused', Mock())
                link, raw = Mock(), Mock()
                port.link, port.raw = link, raw
                failing_close = link.close if link_fails else backend.dispose
                failing_close.side_effect = [OSError('release failed'), None]

                with self.assertRaisesRegex(OSError, 'release failed'):
                    port.shutdown()
                self.assertEqual(port.retiring_handles, (None, link) if link_fails else (raw, None))
                backend.retry_pending_control.assert_not_called()

                port.shutdown()
                self.assertEqual(link.close.call_count, 2 if link_fails else 1)
                self.assertEqual(backend.dispose.call_args_list, [call(raw)] * (1 if link_fails else 2))
                backend.retry_pending_control.assert_called_once_with('1-2')

    def test_aoa_interface_publication_race(self):
        backend = PyUsb.__new__(PyUsb)
        raw = Mock(idVendor=0x18d1, idProduct=0x2d01)
        backend.invoke = Mock()
        with patch('sys.platform', 'win32'):
            for product, code, expected in [(0x2d01, -5, InterfaceNotReady),
                                             (0x2d01, -3, TransportError),
                                             (0x6860, -5, TransportError)]:
                raw.idProduct = product
                cause = OSError(2, 'test')
                cause.backend_error_code = code
                error = TransportError('config')
                error.__cause__ = cause
                backend.invoke.side_effect = error
                with self.assertRaises(TransportError) as caught:
                    backend.active_configuration(raw)
                self.assertIs(type(caught.exception), expected)
        self.assertEqual(backend.invoke.call_count, 3)

    def test_usb_error_keeps_libusb_and_errno_codes(self):
        from usb.core import USBError

        detail = _usb_error_detail(USBError('Pipe error', -32, 32))
        self.assertIn('libusb=-32', detail)
        self.assertIn('errno=32', detail)
        self.assertIn('native=unavailable', detail)

    def test_failed_control_release_retains_old_handle_until_a_retry_succeeds(self):
        import usb.core

        backend = PyUsb.__new__(PyUsb)
        backend.core, backend.util = usb.core, Mock()
        device = Device('1-2', 0x04e8, 0x6860, 6)
        old, fresh = Mock(), Mock(bDeviceClass=0)
        backend.control_handles = {device: (old, False)}
        backend.inventory = {device: fresh}
        backend.active_configuration = Mock(return_value=[])
        native_error = usb.core.USBError('interface busy', -6, 16)
        backend.util.dispose_resources.side_effect = [native_error, native_error, None]

        with self.assertRaises(TransportError) as failure:
            backend.release_control(device)
        self.assertIs(failure.exception.__cause__, native_error)
        self.assertEqual(backend.control_handles[device], (old, True))
        with self.assertRaises(TransportError):
            backend.control(device)
        backend.active_configuration.assert_not_called()

        self.assertIs(backend.control(device), fresh)
        self.assertEqual(backend.control_handles[device], (fresh, False))
        self.assertEqual(backend.util.dispose_resources.call_args_list, [call(old)] * 3)
        backend.active_configuration.assert_called_once_with(fresh)

    def test_control_release_disconnection_discards_removed_usb_instance(self):
        import usb.core

        backend = PyUsb.__new__(PyUsb)
        backend.core, backend.util = usb.core, Mock()
        device, raw = Device('1-2', 0x04e8, 0x6860, 6), Mock()
        backend.control_handles = {device: (raw, False)}
        backend.util.dispose_resources.side_effect = usb.core.USBError('device removed', -4, 19)

        backend.release_control(device)
        backend.release_control(device)
        self.assertNotIn(device, backend.control_handles)
        backend.util.dispose_resources.assert_called_once_with(raw)

    def test_aoa_preflight_failure_keeps_handle_until_cleanup(self):
        import usb.core

        backend = PyUsb.__new__(PyUsb)
        backend.core, backend.util = usb.core, Mock()
        device, raw = Device('1-2', 0x04e8, 0x6860, 6), Mock(bDeviceClass=0)
        backend.control_handles = {}
        backend.inventory = {device: raw}
        raw.get_active_configuration.return_value = [_FakeInterface(0, 8, 6, 0x50)]
        backend.util.dispose_resources.side_effect = [usb.core.USBError('interface busy', -6, 16), None, None]

        with self.assertRaisesRegex(TransportError, 'contains USB storage') as failure:
            request_aoa(backend, device, AccessoryIdentity())
        self.assertIn('libusb=-6', failure.exception.__notes__[0])
        self.assertEqual(backend.control_handles[device], (raw, True))
        backend.util.dispose_resources.assert_called_once_with(raw)
        raw.ctrl_transfer.assert_not_called()

        with self.assertRaisesRegex(TransportError, 'contains USB storage'):
            request_aoa(backend, device, AccessoryIdentity())
        self.assertNotIn(device, backend.control_handles)
        self.assertEqual(backend.util.dispose_resources.call_args_list, [call(raw)] * 3)
        self.assertEqual(raw.get_active_configuration.call_count, 2)
        raw.ctrl_transfer.assert_not_called()

    def test_extra_adb_winusb_interface_is_detected(self):
        interfaces = [
            _FakeInterface(0, 0xff, 0xff, 0),
            _FakeInterface(1, 0xff, 0x42, 1),
        ]
        self.assertTrue(_has_adb_interface(interfaces))
        self.assertFalse(_has_adb_interface(interfaces[:1]))

    def test_accessory_uses_direct_winusb_handle_when_adb_interface_present(self):
        backend = PyUsb.__new__(PyUsb)
        backend.util = Mock()
        backend.inventory = {}
        backend.control_handles = {}
        backend.invoke = Mock(return_value=None)
        handle = Mock(address=8, _i30_direct_bulk=True)
        backend.bulk_handle_factory = Mock(return_value=handle)
        config = _FakeConfiguration([
            _FakeInterface(0, 0xff, 0xff, 0),
            _FakeInterface(1, 0xff, 0x42, 1),
        ])
        backend.active_configuration = Mock(return_value=config)
        device = Device('1-2', 0x18d1, 0x2d01, 8)
        raw = Mock(address=8)

        link = backend.open_accessory(device, raw=raw)

        self.assertIs(link.device, handle)
        self.assertEqual(link.transport, 'winusb-direct')
        self.assertEqual((link.input_endpoint, link.output_endpoint), (0x81, 0x01))
        backend.bulk_handle_factory.assert_called_once_with(
            vendor=0x18d1, product=0x2d01, address=8, interface_number=0,
            input_endpoint=0x81, output_endpoint=0x01)
        backend.util.claim_interface.assert_not_called()
        link.close()
        handle.close.assert_called_once_with()
        backend.util.dispose_resources.assert_not_called()

    def test_direct_winusb_handle_releases_libusb_handle_when_requested(self):
        backend = PyUsb.__new__(PyUsb)
        backend.util = Mock()
        backend.inventory = {}
        backend.control_handles = {}
        backend.invoke = Mock(return_value=None)
        handle = Mock(address=8, _i30_direct_bulk=True)
        backend.bulk_handle_factory = Mock(return_value=handle)
        config = _FakeConfiguration([
            _FakeInterface(0, 0xff, 0xff, 0),
            _FakeInterface(1, 0xff, 0x42, 1),
        ])
        backend.active_configuration = Mock(return_value=config)
        raw = Mock(address=8)

        link = backend.open_accessory(
            Device('1-2', 0x18d1, 0x2d01, 8), raw=raw, release_libusb=True)

        self.assertEqual(link.transport, 'winusb-direct')
        backend.util.dispose_resources.assert_called_once_with(raw)
        backend.bulk_handle_factory.assert_called_once()
        link.close()
        handle.close.assert_called_once_with()
        backend.util.dispose_resources.assert_called_once_with(raw)

    def test_accessory_without_adb_interface_keeps_libusb_claim(self):
        backend = PyUsb.__new__(PyUsb)
        backend.util = Mock()
        backend.inventory = {}
        backend.control_handles = {}
        backend.invoke = Mock(side_effect=lambda function, *args, **kwargs: function(*args, **kwargs))
        backend.bulk_handle_factory = Mock(side_effect=AssertionError('unexpected direct handle'))
        config = _FakeConfiguration([_FakeInterface(0, 0xff, 0xff, 0)])
        backend.active_configuration = Mock(return_value=config)
        device = Device('1-2', 0x18d1, 0x2d00, 7)
        raw = Mock(address=7)

        link = backend.open_accessory(device, raw=raw)

        self.assertIs(link.device, raw)
        self.assertEqual(link.transport, 'libusb')
        backend.util.claim_interface.assert_called_once_with(raw, 0)
        link.close()
        backend.util.dispose_resources.assert_called_once_with(raw)

    @staticmethod
    def _open_backend(config):
        backend = PyUsb.__new__(PyUsb)
        backend.util = Mock()
        backend.inventory = {}
        backend.control_handles = {}
        backend.invoke = Mock(side_effect=lambda function, *args, **kwargs: function(*args, **kwargs))
        backend.bulk_handle_factory = Mock(side_effect=AssertionError("unexpected direct handle"))
        backend.active_configuration = Mock(return_value=config)
        return backend

    def test_accessory_descriptor_search_skips_adb_interface(self):
        config = _FakeConfiguration([
            _FakeInterface(0, 0xff, 0x42, 1,
                           [_FakeEndpoint(0x83), _FakeEndpoint(0x03)]),
            _FakeInterface(1, 0xff, 0xff, 0,
                           [_FakeEndpoint(0x85), _FakeEndpoint(0x05)]),
        ])
        backend = self._open_backend(config)
        raw = Mock(address=7)

        link = backend.open_accessory(Device('1-2', 0x18d1, 0x2d01, 7), raw=raw)

        self.assertEqual((link.input_endpoint, link.output_endpoint), (0x85, 0x05))
        backend.util.claim_interface.assert_called_once_with(raw, 1)
        link.close()

    def test_accessory_accepts_aoa2_data_with_audio_product(self):
        backend = self._open_backend(_FakeConfiguration([_FakeInterface(0, 0xff, 0xff, 0)]))
        raw = Mock(address=9)

        link = backend.open_accessory(Device('1-3', 0x18d1, 0x2d05, 9), raw=raw)

        self.assertEqual((link.input_endpoint, link.output_endpoint), (0x81, 0x01))
        backend.util.claim_interface.assert_called_once_with(raw, 0)
        link.close()

    def test_accessory_rejects_audio_only_product(self):
        device = Device('1-2', 0x18d1, 0x2d02, 8)
        self.assertFalse(device.accessory)
        backend = self._open_backend(_FakeConfiguration([_FakeInterface(0, 1, 2, 0)]))
        with self.assertRaisesRegex(TransportError, "no AOA accessory data interface"):
            backend.open_accessory(device, raw=Mock(address=8))

    def test_accessory_rejects_missing_and_malformed_bulk_endpoint(self):
        configurations = [
            _FakeConfiguration([_FakeInterface(0, 0xff, 0xff, 0,
                                               [_FakeEndpoint(0x81), _FakeEndpoint(0x01, attributes=3)])]),
            _FakeConfiguration([_FakeInterface(0, 0xff, 0xff, 0,
                                               [_FakeEndpoint(0x81, max_packet=0), _FakeEndpoint(0x01)])]),
        ]
        for config in configurations:
            with self.subTest(config=config), self.assertRaisesRegex(TransportError, "bulk endpoints"):
                self._open_backend(config).open_accessory(
                    Device('1-2', 0x18d1, 0x2d00, 7), raw=Mock(address=7))


class Gd13myProjectionTests(unittest.TestCase):
    def test_pcm_restart_evidence_distinguishes_transport_from_audible_output(self):
        from verify_gd13my_virtual_phone import GearheadStartupPhone, capture_tone, captured_tones

        peer = GearheadStartupPhone.__new__(GearheadStartupPhone)
        peer.clock = lambda: 0
        peer.send = Mock()
        peer.quiescing = False
        peer.pcm_hz = 500
        peer.pcm_burst = 1
        peer.pcm_start_tick = 0
        peer.pcm_last_ack_tick = None
        peer.pcm_stopped = False
        with patch('verify_gd13my_virtual_phone.monotonic', return_value=100):
            peer.start_playback(36)
        self.assertTrue(peer.awaiting_pcm())
        first = peer.pcm_payload[8:]
        peer.pcm_due = 100.35
        with patch('verify_gd13my_virtual_phone.monotonic', return_value=100.34):
            peer.pump_playback()
        self.assertEqual(peer.pcm_session, 36)
        with patch('verify_gd13my_virtual_phone.monotonic', return_value=100.35):
            peer.pump_playback()
        restarted = peer.pcm_payload[8:]
        self.assertEqual(restarted, capture_tone(550)[8:])
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'capture.wav'
            with wave.open(str(path), 'wb') as wav:
                wav.setparams((2, 2, 48000, 0, 'NONE', 'not compressed'))
                wav.writeframes(first)
            self.assertEqual(captured_tones(path, (500, 550)), {500: 1, 550: 0})
            with wave.open(str(path), 'wb') as wav:
                wav.setparams((2, 2, 48000, 0, 'NONE', 'not compressed'))
                wav.writeframes(first + restarted)
            self.assertEqual(captured_tones(path, (500, 550)), {500: 1, 550: 1})

    def test_pcm_capture_allows_progress_but_bounds_stall_and_total_time(self):
        from verify_gd13my_virtual_phone import GUEST_TICKS_PER_SECOND, GearheadStartupPhone

        peer = GearheadStartupPhone.__new__(GearheadStartupPhone)
        peer.pcm_hz = 500
        peer.pcm_start_tick = 0
        peer.pcm_last_ack_tick = None
        peer.pcm_stopped = False
        peer.clock = lambda: 22 * GUEST_TICKS_PER_SECOND
        self.assertFalse(peer.awaiting_pcm())
        peer.pcm_last_ack_tick = 21 * GUEST_TICKS_PER_SECOND
        self.assertTrue(peer.awaiting_pcm())
        peer.pcm_last_ack_tick = 59 * GUEST_TICKS_PER_SECOND
        peer.clock = lambda: 60 * GUEST_TICKS_PER_SECOND
        self.assertFalse(peer.awaiting_pcm())

    def test_host_aoa_retries_once_then_bounds_reenumeration_wait(self):
        target = Device('1-2', 0x1234, 0x5678, 8)
        raw = Mock(bDeviceClass=0, speed=3, bMaxPacketSize0=64)
        backend = Mock()
        backend.devices.return_value = [target]
        backend.get_device.return_value = raw
        backend.active_configuration.return_value = []
        status = Mock()
        with (patch('gd13my_usb_pc.PyUsb', return_value=backend),
              patch('gd13my_usb_pc.monotonic', return_value=10) as clock,
              patch('gd13my_usb_pc.request_aoa', side_effect=[Timeout('late'), 2]) as switch):
            port = PhonePort('1-2', 'unused', status)
            self.assertFalse(port.poll())
            clock.return_value = 11
            self.assertFalse(port.poll())
            self.assertEqual(switch.call_count, 2)
            self.assertIn('USB 재열거 대기', status.call_args.args[0])
            clock.return_value = 20
            self.assertFalse(port.poll())
            self.assertIn('USB 다시 연결', status.call_args.args[0])
            clock.return_value = 30
            self.assertFalse(port.poll())
            self.assertEqual(switch.call_count, 2)
            self.assertFalse(port.controller.connected)

    def test_reverse_priority_discards_queued_gesture_even_if_it_clears_before_poll(self):
        projection = Projection(None, SimpleQueue(), Path('bench'))
        projection.worker = Mock()
        projection.ready.set()
        projection.latest = b'old'
        projection.queue('pointer', 'ACTION_DOWN', 20, 10)
        projection.queue('key', 'HOME', True)
        projection.set_priority('rear', True)
        self.assertIsNone(projection.frame())
        projection.queue('pointer', 'ACTION_MOVED', 22, 12)
        projection.set_priority('rear', False)
        self.assertIsNone(projection.frame())
        host = Mock(blockers=set())
        projection.poll_input(host)
        host.session.release_input.assert_called_once_with()
        host.session.pointer.assert_not_called()
        host.button.assert_not_called()

    def test_closing_projection_rejects_late_usb_handoff(self):
        projection = Projection(None, SimpleQueue(), Path('bench'))
        projection.close()
        link = Mock()
        with patch('gd13my_projection.Thread') as thread:
            projection.start((link, b'version'))
            thread.assert_not_called()
        link.close.assert_called_once_with()

    @unittest.skipIf(av is None, 'PyAV unavailable')
    def test_virtual_unplug_waits_for_pending_pong_with_a_deadline(self):
        from verify_gd13my_virtual_phone import NativeIntegrationRun

        run = NativeIntegrationRun.__new__(NativeIntegrationRun)
        run.stage, run.detach_deadline = 'quiesce', 3
        run.uart = Mock(output=b'trace')
        run.clock_ticks, run.queue_contact, run.log_milestone = Mock(), Mock(), Mock()
        run.soak_started = None
        run.phone_port = phone = Mock(pings_sent=1, pongs=0, outgoing=b'')
        with patch('verify_gd13my_virtual_phone.monotonic', return_value=1) as clock:
            run.inspect_projection()
            phone.controller.set_cable.assert_not_called()
            phone.pongs = 1
            run.inspect_projection()
            self.assertEqual(run.stage, 'detached')
            self.assertEqual(run.detached_at, len(run.uart.output))
            run.stage, phone.pongs = 'quiesce', 0
            clock.return_value = 4
            run.inspect_projection()
            self.assertEqual(run.stage, 'detached')
            self.assertEqual(phone.controller.set_cable.call_count, 2)

    def test_bulk_transfer_diagnostics_record_actual_lengths_and_aggregate(self):
        port = PhonePort.__new__(PhonePort)
        port.diag = Mock()
        port.bulk_metrics = {}
        port.bulk_diag_deadline = float('inf')

        with patch('gd13my_usb_pc.USB_DIAGNOSTICS', True):
            port.record_bulk('out', 0x01, 10, 10)
            port.record_bulk('in', 0x81, 512, 0)
        port.flush_bulk_diagnostics(now=1.0)

        events = [call.args[0] for call in port.diag.call_args_list]
        self.assertEqual(events.count('bulk_transfer'), 2)
        self.assertEqual(events.count('bulk_summary'), 2)
        summaries = [call.kwargs for call in port.diag.call_args_list if call.args[0] == 'bulk_summary']
        input_summary = next(row for row in summaries if row['direction'] == 'in')
        self.assertEqual(input_summary['requested_bytes'], 512)
        self.assertEqual(input_summary['actual_bytes'], 0)
        self.assertEqual(input_summary['zero'], 1)

    def test_guest_usb_waits_until_accessory_interface_can_be_claimed(self):
        class Configuration(list):
            bConfigurationValue = 1

        phone = PhonePort.__new__(PhonePort)
        phone.requested_port = phone.port = '1-2'
        phone.next_poll = 0
        phone.version_deadline = phone.recovery_candidate = None
        phone.device = phone.raw = phone.link = None
        phone.controller, phone.backend, phone.notify = Mock(), Mock(), Mock()
        accessory = Device(phone.port, 0x18d1, 0x2d01, 6)
        raw = Mock(speed=3, bMaxPacketSize0=64)
        link = Mock(input_endpoint=0x81, output_endpoint=0x01)
        phone.backend.devices.return_value = [accessory]
        phone.backend.get_device.return_value = raw
        phone.backend.active_configuration.return_value = Configuration()
        phone.backend.open_accessory.side_effect = [InterfaceNotReady('WinUSB is starting'), link]

        self.assertFalse(phone.poll())
        self.assertIsNone(phone.device)
        phone.controller.set_cable.assert_not_called()

        phone.next_poll = 0
        phone.recovery_candidate = accessory
        self.assertTrue(phone.poll())
        self.assertIs(phone.link, link)
        link.reset_bulk_endpoints.assert_called_once_with()
        self.assertIsNone(phone.recovery_candidate)
        phone.controller.set_cable.assert_called_once_with(True, True)

    def test_entity_not_found_reports_windows_driver_binding_for_non_samsung(self):
        from usb.core import USBError

        port = PhonePort.__new__(PhonePort)
        port.port = '1-2'
        port.next_poll = 0
        port.version_deadline = None
        port.device = None
        port.controller, port.backend, port.notify = Mock(), Mock(), Mock()
        port.backend.devices.return_value = [Device(port.port, 0x22b8, 0x2e82, 13)]
        error = TransportError('Entity not found')
        error.__cause__ = USBError('Entity not found', error_code=-5)
        port.backend.active_configuration.side_effect = error

        with patch('gd13my_usb_pc.sys.platform', 'win32'):
            self.assertFalse(port.poll())

        self.assertIn('WinUSB 바인딩', port.notify.call_args.args[0])
        port.backend.dispose.assert_called_once_with(port.backend.get_device.return_value)
        port.controller.set_cable.assert_not_called()

    def test_explicit_non_samsung_port_switches_once_before_guest_sees_accessory(self):
        port = PhonePort.__new__(PhonePort)
        port.port = '1-2'
        port.next_poll = 0
        port.version_deadline = port.recovery_candidate = None
        port.device = None
        port.controller, port.backend, port.notify = Mock(), Mock(), Mock()
        phone = Device(port.port, 0x22b8, 0x2e82, 13)
        port.backend.devices.return_value = [phone]
        port.backend.get_device.return_value = Mock(speed=3, bMaxPacketSize0=64, bDeviceClass=0)
        port.backend.active_configuration.return_value = _FakeConfiguration([])
        port.backend.control_in.return_value = b'\x02\x00'

        self.assertFalse(phone.accessory)
        self.assertFalse(port.poll())
        self.assertIsNone(port.device)
        port.controller.set_cable.assert_not_called()
        port.backend.control_in.assert_called_once_with(phone, 51, 2, 1000)
        self.assertEqual([call.args[1] for call in port.backend.control_out.call_args_list],
                         [52, 52, 52, 52, 53])
        port.backend.release_control.assert_called_once_with(phone)
        port.next_poll = 0
        self.assertFalse(port.poll())
        port.backend.control_in.assert_called_once()

        accessory = Device(port.port, 0x18d1, 0x2d01, 14)
        port.backend.devices.return_value = [accessory]
        port.backend.open_accessory.return_value = object()
        port.next_poll = 0
        self.assertTrue(port.poll())
        port.backend.open_accessory.assert_called_once()
        port.controller.set_cable.assert_called_once_with(True, True)

    def test_open_aoa_winusb_uses_registered_mi_and_keeps_samsung_binding(self):
        guid = '{b71d9481-9258-476c-a633-4de218a89389}'
        generic = r'\\?\usb#vid_18d1&pid_2d01&mi_00#other#' + guid
        adb = r'\\?\usb#vid_18d1&pid_2d01&mi_01#other#' + guid
        samsung = r'\\?\usb#vid_18d1&pid_2d01&ms_comp_mtp&samsung_android#s26#' + SAMSUNG_AOA_INTERFACE_GUID
        args = dict(vendor=0x18d1, product=0x2d01, address=6, interface_number=0,
                    input_endpoint=0x81, output_endpoint=1)
        with (patch('i30_receiver.usb_winusb._registered_winusb_guids', return_value=[guid]),
              patch('i30_receiver.usb_winusb.interface_paths',
                    side_effect=lambda g: [generic, adb] if g == guid else []),
              patch('i30_receiver.usb_winusb.WinUsbBulkHandle') as open_handle):
            open_aoa_bulk_handle(**args)
            open_handle.assert_called_once_with(generic, 6, 0x81, 1)
        with (patch('i30_receiver.usb_winusb._registered_winusb_guids', return_value=[]),
              patch('i30_receiver.usb_winusb.interface_paths', return_value=[samsung]),
              patch('i30_receiver.usb_winusb.WinUsbBulkHandle') as open_handle):
            open_aoa_bulk_handle(**args)
            open_handle.assert_called_once_with(samsung, 6, 0x81, 1)

    def test_phone_port_control_uses_direct_winusb_control_transfer(self):
        port = PhonePort.__new__(PhonePort)
        direct = Mock()
        direct.control_transfer.return_value = b'\x12\x01\x02'
        port.link = Mock(transport='winusb-direct', device=direct)
        port.raw = Mock()
        port.raw.ctrl_transfer.side_effect = AssertionError('libusb control must not be used')
        port.backend = Mock()
        port.backend.invoke.side_effect = lambda function, *args, **kwargs: function(*args, **kwargs)
        port.trace = Mock()
        port.diag = Mock()

        result = port.control((0x80, 6, 0x0100, 0, 3), b'')

        self.assertEqual(result, b'\x12\x01\x02')
        direct.control_transfer.assert_called_once_with(
            0x80, 6, 0x0100, 0, 3, b'', timeout=750)
        port.raw.ctrl_transfer.assert_not_called()

    def test_phone_port_acknowledges_set_interface_without_device_transfer(self):
        port = PhonePort.__new__(PhonePort)
        port.link = Mock(transport='winusb-direct', device=Mock())
        port.raw = Mock()
        port.backend = Mock()
        port.backend.invoke.side_effect = AssertionError('SET_INTERFACE must stay local')
        port.trace = Mock()
        port.diag = Mock()

        result = port.control((0, 3, 3, 0, 0), b'')

        self.assertEqual(result, b'')
        port.link.device.control_transfer.assert_not_called()
        port.raw.ctrl_transfer.assert_not_called()
        port.trace.assert_called_once_with('WinCE USB SET_INTERFACE alt=3 interface=0')

    def test_version_option_fragments_do_not_trigger_false_recovery(self):
        valid = bytes.fromhex('0003000e00020001000700000a040a020801')
        for raw in (valid, valid[:-1], valid+b'x', valid[:-2]+b'\x00\x01',
                    VERSION_RESPONSE[:9]+b'\x08\x00\x00', b'\x00\x03\xff\xff'):
            with self.subTest(size=len(raw)):
                port = PhonePort.__new__(PhonePort)
                port.device, port.config = Mock(accessory=True), 1
                port.link = Mock(input_endpoint=0x81)
                port.notify = port.diag = Mock()
                port.version_input, port.version_packet = bytearray(), None
                port.version_deadline, port.version_retries = 7, 1
                fragments = (raw[:3], raw[3:12], raw[12:])
                port.read_bulk_packet = Mock(side_effect=fragments)
                for index, piece in enumerate(fragments):
                    self.assertEqual(port.read(0x81, 512), piece)
                    ok = raw == valid and index == 2
                    self.assertEqual(port.version_packet, valid if ok else None)
                    self.assertEqual(port.version_deadline, None if ok else 7)
                    self.assertEqual(port.version_retries, 0 if ok else 1)

    def test_phone_port_transfers_a_single_handle_after_complete_version(self):
        port = PhonePort.__new__(PhonePort)
        port.link, port.controller, port.notify, port.trace = Mock(), Mock(), Mock(), Mock()
        port.device, port.raw, port.config = Mock(), port.link.device, 1
        port.link.input_endpoint, port.link.output_endpoint = 0x81, 0x01
        port.bulk_reader = port.bulk_input = None
        port.backend = Mock()
        port.backend.invoke.return_value = len(VERSION_REQUEST)
        port.read_bulk_packet = Mock(side_effect=(VERSION_RESPONSE[:7], VERSION_RESPONSE[7:]))
        port.write(0x01, VERSION_REQUEST)
        self.assertIsNone(port.take_projection_link())
        port.read(0x81, 512)
        self.assertIsNone(port.take_projection_link())
        port.read(0x81, 512)
        link = port.link
        self.assertEqual(port.take_projection_link(), (link, VERSION_RESPONSE))
        self.assertIsNone(port.take_projection_link())
        port.controller.set_cable.assert_called_once_with(False)
        self.assertEqual(port.next_poll, float('inf'))
        link.close.assert_not_called()
        port.backend.dispose.assert_not_called()

    def test_close_diagnostics_do_not_claim_a_retained_handle_was_closed(self):
        for retained in (False, True):
            with self.subTest(retained=retained):
                port = PhonePort.__new__(PhonePort)
                device = Mock()
                device.close_status = {'winusb_free': False, 'winusb_error': 6,
                                       'file_close': True, 'file_error': None}
                link = Mock(device=device, interface_number=0)
                port.device, port.raw, port.link = Mock(), device, link
                port.controller, port.backend = Mock(), Mock()
                port.controller.connected = False
                port.bulk_reader = None
                port.reset = Mock()
                port.flush_bulk_diagnostics = Mock()
                port.diag = Mock()
                port.close_device(keep_link=retained)
                if retained:
                    link.close.assert_not_called()
                else:
                    link.close.assert_called_once()
                fields = port.diag.call_args.kwargs
                self.assertEqual(fields['link_retained'], retained)
                self.assertEqual(fields['winusb_free'], None if retained else False)
                self.assertEqual(fields['winusb_error'], None if retained else 6)

    def test_handoff_waits_for_reader_then_disposes_only_separate_control_handle(self):
        port = PhonePort.__new__(PhonePort)
        raw, link = Mock(), Mock()
        port.raw, port.link, port.device = raw, link, Mock()
        port.controller, port.backend = Mock(), Mock()
        port.version_packet = VERSION_RESPONSE
        port.bulk_reader, port.bulk_input = Mock(), Mock()
        port.bulk_input.cancel.return_value = False
        ordering = Mock()
        reader = port.bulk_reader
        ordering.attach_mock(reader.shutdown, 'shutdown')
        ordering.attach_mock(port.backend.dispose, 'dispose')
        with patch('gd13my_usb_pc.wait', ordering.wait):
            self.assertEqual(port.take_projection_link(), (link, VERSION_RESPONSE))
        self.assertEqual([item[0] for item in ordering.mock_calls], ['wait', 'shutdown', 'dispose'])
        port.backend.dispose.assert_called_once_with(raw)
        link.close.assert_not_called()
        self.assertIsNone(port.take_projection_link())

    def test_failed_handoff_releases_unclaimed_data_handle(self):
        port = PhonePort.__new__(PhonePort)
        port.link = link = Mock()
        port.raw = raw = Mock()
        port.controller, port.backend = Mock(), Mock()
        port.bulk_reader = port.bulk_input = None
        port.version_packet = VERSION_RESPONSE
        port.flush_bulk_diagnostics = Mock(side_effect=OSError('log write failed'))
        with self.assertRaisesRegex(OSError, 'log write failed'):
            port.take_projection_link()
        link.close.assert_called_once_with()
        port.backend.dispose.assert_called_once_with(raw)
        self.assertIsNone(port.take_projection_link())
        self.assertEqual(port.next_poll, float('inf'))

    def test_virtual_detach_failure_still_drains_reads_and_closes_physical_handles(self):
        for handoff in (False, True):
            with self.subTest(handoff=handoff):
                port = PhonePort.__new__(PhonePort)
                port.raw, port.link, port.device = Mock(), Mock(), Mock()
                raw, link = port.raw, port.link
                port.controller, port.backend = Mock(connected=False), Mock()
                port.version_packet = VERSION_RESPONSE
                port.bulk_reader, port.bulk_input = Mock(), Mock()
                port.bulk_input.cancel.return_value = False
                port.controller.set_cable.side_effect = OSError('virtual disconnect failed')
                order = Mock()
                order.attach_mock(port.controller.set_cable, 'detach')
                order.attach_mock(port.bulk_reader.shutdown, 'shutdown_reader')
                order.attach_mock(link.close, 'close_link')
                order.attach_mock(port.backend.dispose, 'dispose_raw')

                with (patch('gd13my_usb_pc.wait', order.drain),
                      self.assertRaisesRegex(OSError, 'virtual disconnect failed')):
                    if handoff:
                        port.take_projection_link()
                    else:
                        port.close_device()
                handle_calls = ['dispose_raw', 'close_link'] if handoff else ['close_link', 'dispose_raw']
                self.assertEqual([call[0] for call in order.mock_calls],
                                 ['detach', 'drain', 'shutdown_reader', *handle_calls])
                self.assertIsNone(port.bulk_reader)
                self.assertIsNone(port.bulk_input)
                self.assertIsNone(port.link)
                self.assertIsNone(port.version_packet)

    def test_close_waits_for_a_running_usb_read_before_releasing_the_link(self):
        port = PhonePort.__new__(PhonePort)
        raw, link = Mock(), Mock()
        port.raw, port.link, port.device = raw, link, Mock()
        port.controller, port.backend = Mock(connected=False), Mock()
        port.bulk_reader = port.bulk_input = None
        reading, draining, allow_completion = Event(), Event(), Event()
        read_finished = Event()
        errors = []

        def blocked_read(_operation, _address, _size, *, timeout):
            self.assertEqual(timeout, 15)
            reading.set()
            if not allow_completion.wait(3):
                raise Timeout('test did not release the blocked USB read')
            read_finished.set()
            return b''

        def marked_wait(futures):
            draining.set()
            return wait_for_futures(futures)

        def close_port():
            try:
                port.close_device()
            except Exception as error:
                errors.append(error)

        port.backend.invoke.side_effect = blocked_read
        link.close.side_effect = lambda: self.assertTrue(read_finished.is_set())
        with self.assertRaises(UsbTransferPending):
            port.read_bulk_packet(link, 0x81, 512)
        thread = Thread(target=close_port)
        try:
            self.assertTrue(reading.wait(2))
            with patch('gd13my_usb_pc.wait', marked_wait):
                thread.start()
                self.assertTrue(draining.wait(2))
                self.assertFalse(read_finished.is_set())
                link.close.assert_not_called()
                port.backend.dispose.assert_not_called()
        finally:
            allow_completion.set()
            if thread.ident is None:
                port.close_device()
            else:
                thread.join(3)
        self.assertFalse(thread.is_alive())
        self.assertEqual(errors, [])
        link.close.assert_called_once_with()
        port.backend.dispose.assert_called_once_with(raw)

    def test_interrupted_reader_drain_retains_handles_for_a_safe_retry(self):
        for handoff in (False, True):
            with self.subTest(handoff=handoff):
                port = PhonePort.__new__(PhonePort)
                raw, link = Mock(), Mock()
                device = Device('1-2', 0x18d1, 0x2d01, 6)
                port.raw, port.link, port.device = raw, link, device
                port.requested_port = port.port = device.port
                port.next_poll = 0
                port.recovery_candidate = None
                port.version_packet = VERSION_RESPONSE
                port.controller, port.backend = Mock(connected=False, pending_reads=set()), Mock()
                port.diag, port.notify = Mock(), Mock()
                port.bulk_reader = None
                port.bulk_input = Mock()
                port.bulk_input.cancel.return_value = False
                pending = port.bulk_input
                new_raw = Mock(speed=3, bMaxPacketSize0=64, bDeviceClass=0)
                new_link = Mock(input_endpoint=0x81, output_endpoint=1)
                port.backend.get_device.return_value = new_raw
                port.backend.active_configuration.return_value = _FakeConfiguration([])
                port.backend.open_accessory.return_value = new_link

                def enumerate_after_drain():
                    link.close.assert_called_once_with()
                    port.backend.dispose.assert_called_once_with(raw)
                    return [device]

                port.backend.devices.side_effect = enumerate_after_drain

                with (patch('gd13my_usb_pc.wait', side_effect=InterruptedError('reader wait interrupted')),
                      patch('gd13my_usb_pc.monotonic', return_value=1)):
                    if handoff:
                        self.assertIsNone(port.take_projection_link())
                    else:
                        with self.assertRaisesRegex(InterruptedError, 'reader wait interrupted'):
                            port.close_device()
                link.close.assert_not_called()
                port.backend.dispose.assert_not_called()
                self.assertIsNone(port.link)
                self.assertIs(port.bulk_input, pending)
                self.assertIsNone(port.take_projection_link())

                with patch('gd13my_usb_pc.wait') as drain, patch('gd13my_usb_pc.monotonic', return_value=2):
                    self.assertTrue(port.poll())
                drain.assert_called_once_with((pending,))
                port.backend.devices.assert_called_once_with()
                link.close.assert_called_once_with()
                port.backend.dispose.assert_called_once_with(raw)
                self.assertIsNone(port.bulk_input)
                self.assertIs(port.link, new_link)
                self.assertIsNone(port.take_projection_link())
                port.version_packet = VERSION_RESPONSE
                self.assertEqual(port.take_projection_link(), (new_link, VERSION_RESPONSE))
                self.assertEqual(port.next_poll, float('inf'))
                self.assertIsNone(port.take_projection_link())
                new_link.close.assert_not_called()

    def test_reader_shutdown_error_retains_handles_until_shutdown_succeeds(self):
        port = PhonePort.__new__(PhonePort)
        raw, link, reader = Mock(), Mock(), Mock()
        port.raw, port.link, port.device = raw, link, Mock()
        port.controller, port.backend = Mock(connected=False), Mock()
        port.diag, port.notify = Mock(), Mock()
        port.requested_port = port.port = '1-2'
        port.backend.devices.return_value = []
        port.version_packet = VERSION_RESPONSE
        port.bulk_reader, port.bulk_input = reader, None
        reader.shutdown.side_effect = [RuntimeError('reader join interrupted'), InterruptedError('retry interrupted'), None]

        with patch('gd13my_usb_pc.monotonic', return_value=1):
            self.assertIsNone(port.take_projection_link())
            self.assertFalse(port.poll())
        reader.shutdown.assert_called_once_with(cancel_futures=True)
        port.backend.devices.assert_not_called()
        link.close.assert_not_called()
        port.backend.dispose.assert_not_called()
        self.assertIs(port.bulk_reader, reader)
        self.assertIsNone(port.take_projection_link())

        with patch('gd13my_usb_pc.monotonic', return_value=2):
            self.assertFalse(port.poll())
        reader.shutdown.assert_has_calls([call(cancel_futures=True)] * 2)
        port.backend.devices.assert_not_called()
        link.close.assert_not_called()

        with patch('gd13my_usb_pc.monotonic', return_value=3):
            self.assertFalse(port.poll())
        self.assertEqual(reader.shutdown.call_args_list, [call(cancel_futures=True)] * 3)
        port.backend.devices.assert_called_once_with()
        link.close.assert_called_once_with()
        port.backend.dispose.assert_called_once_with(raw)
        self.assertIsNone(port.bulk_reader)

    def test_version_write_timeout_schedules_reset_and_discards_old_response(self):
        port = PhonePort.__new__(PhonePort)
        port.link, port.backend, port.notify = Mock(), Mock(), Mock()
        port.device, port.config = Mock(), 1
        port.link.output_endpoint = 0x01
        port.version_input, port.version_packet = bytearray(), VERSION_RESPONSE
        port.diag = Mock()
        port.backend.invoke.side_effect = Timeout('USB I/O timed out', native_error=121, operation='bulk write')

        with self.assertRaisesRegex(UsbTransferError, 'USB I/O timed out'):
            port.write(0x01, VERSION_REQUEST)

        message, = port.notify.call_args.args
        self.assertIn('WinCE Android Auto 버전 요청', message)
        self.assertIsNotNone(port.version_deadline)
        self.assertIsNone(port.version_input)
        self.assertIsNone(port.take_projection_link())
        port.link.close.assert_not_called()
        event = port.diag.call_args
        self.assertEqual(event.args[0], 'first_bulk_out_failed')
        self.assertEqual(event.kwargs['native_error'], 121)
        self.assertEqual(event.kwargs['native_operation'], 'bulk_write')

    def test_version_pipe_setup_failure_does_not_schedule_a_reply_timeout(self):
        port = PhonePort.__new__(PhonePort)
        port.device, port.config = Mock(), 1
        port.link = Mock(output_endpoint=0x01)
        port.backend, port.controller, port.notify, port.diag = Mock(), Mock(pending_reads={}), Mock(), Mock()
        port.version_input, port.version_packet = bytearray(), VERSION_RESPONSE
        port.version_deadline, port.next_poll = 2, 20
        port.recover_version = Mock()
        port.backend.invoke.side_effect = TransportError('pipe setup failed', native_error=121,
                                                         operation='pipe timeout setup')

        with patch('gd13my_usb_pc.monotonic', return_value=3):
            with self.assertRaisesRegex(UsbTransferError, 'pipe setup failed'):
                port.write(0x01, VERSION_REQUEST)
            self.assertFalse(port.poll())
        self.assertIsNone(port.version_deadline)
        self.assertIsNone(port.version_input)
        self.assertIsNone(port.take_projection_link())
        port.recover_version.assert_not_called()
        port.link.close.assert_not_called()
        event = port.diag.call_args
        self.assertEqual(event.args[0], 'first_bulk_out_failed')
        self.assertEqual(event.kwargs['native_error'], 121)
        self.assertEqual(event.kwargs['native_operation'], 'pipe_timeout_setup')

    def test_stale_version_retry_is_limited_and_uses_the_same_accessory(self):
        port = PhonePort.__new__(PhonePort)
        port.requested_port = port.port = '1-2'
        port.device = Device('1-2', 0x18d1, 0x2d01, 6)
        port.version_retries = 0
        port.version_deadline = 1
        port.close_device, port.notify = Mock(), Mock()
        with patch('gd13my_usb_pc.monotonic', return_value=2):
            self.assertTrue(port.poll())
        self.assertEqual(port.recovery_candidate, port.device)
        self.assertIsNone(port.version_deadline)
        self.assertTrue(port.recover_version())
        self.assertFalse(port.recover_version())
        self.assertEqual(port.close_device.call_count, 2)
        self.assertIn('케이블을 다시 연결', port.notify.call_args.args[0])

    def test_auto_recovery_stays_on_failed_port_and_forgets_old_address(self):
        class Config(list):
            bConfigurationValue = 1

        phone = PhonePort.__new__(PhonePort)
        phone.requested_port = 'auto'
        phone.port = '1-2'
        phone.device = Device('1-2', 0x18d1, 0x2d01, 6)
        phone.version_retries = 1
        phone.close_device, phone.notify = Mock(), Mock()
        phone.controller, phone.backend = Mock(), Mock()
        self.assertTrue(phone.recover_version())
        self.assertEqual(phone.port, '1-2')
        self.assertEqual(phone.version_retries, 2)
        phone.device = None
        phone.next_poll = 0
        new = Device('1-2', 0x18d1, 0x2d01, 8)
        other = Device('1-3', 0x18d1, 0x2d01, 6)
        phone.backend.devices.return_value = [other, new]
        phone.backend.get_device.return_value = Mock(speed=3, bMaxPacketSize0=64)
        phone.backend.active_configuration.return_value = Config()
        phone.backend.open_accessory.return_value = Mock(input_endpoint=0x81, output_endpoint=1)
        self.assertTrue(phone.poll())
        phone.backend.get_device.assert_called_once_with(new)
        self.assertEqual(phone.version_retries, 0)
        self.assertIsNone(phone.recovery_candidate)
        phone.link.reset_bulk_endpoints.assert_not_called()

    def test_failed_virtual_attach_releases_link_and_allows_same_device_to_be_reopened(self):
        port = PhonePort.__new__(PhonePort)
        port.requested_port = port.port = '1-2'
        port.device = port.raw = port.link = None
        port.bulk_reader = port.bulk_input = None
        port.version_deadline = port.recovery_candidate = None
        port.next_poll = 0
        port.controller, port.backend, port.diag, port.notify = Mock(connected=False), Mock(), Mock(), Mock()
        port.controller.set_cable.side_effect = [OSError('virtual attach failed'), None, None]
        device = Device('1-2', 0x18d1, 0x2d01, 6)
        port.backend.devices.return_value = [device]
        raw_handles = [Mock(speed=3, bMaxPacketSize0=64, bDeviceClass=0) for _ in range(2)]
        links = [Mock(input_endpoint=0x81, output_endpoint=0x01) for _ in range(2)]
        port.backend.get_device.side_effect = raw_handles
        port.backend.active_configuration.return_value = _FakeConfiguration([])
        port.backend.open_accessory.side_effect = links

        with patch('gd13my_usb_pc.monotonic', return_value=1):
            with self.assertRaisesRegex(OSError, 'virtual attach failed'):
                port.poll()
        self.assertIsNone(port.device)
        self.assertIsNone(port.raw)
        self.assertIsNone(port.link)
        links[0].close.assert_called_once_with()
        port.backend.dispose.assert_called_once_with(raw_handles[0])

        with patch('gd13my_usb_pc.monotonic', return_value=2):
            self.assertTrue(port.poll())
        self.assertEqual(port.device, device)
        self.assertIs(port.link, links[1])
        self.assertEqual(port.controller.set_cable.call_args_list,
                         [call(True, True), call(False), call(True, True)])
        links[1].close.assert_not_called()

    def test_trial_ready_poll_drains_only_completed_success_with_guest_request(self):
        from concurrent.futures import Future
        port = PhonePort.__new__(PhonePort)
        port.controller = Mock(pending_reads={1})
        port.controller.retry_bulk_reads.return_value = True
        port.version_deadline = None
        port.next_poll, port.next_bulk_retry = 9, 2.005
        with patch('gd13my_usb_pc.monotonic', return_value=2.001), patch('gd13my_usb_pc.READY_POLL', True):
            for status in ('absent', 'waiting', 'cancelled', 'timeout', 'ready'):
                future = Future()
                port.bulk_input = None if status == 'absent' else future
                if status == 'cancelled':
                    future.cancel()
                elif status == 'timeout':
                    future.set_exception(Timeout('slow'))
                elif status == 'ready':
                    future.set_result(b'ordered')
                self.assertEqual(port.poll(), status == 'ready')
            port.controller.pending_reads.clear()
            self.assertFalse(port.poll())
            port.controller.pending_reads.add(1)
            with patch('gd13my_usb_pc.READY_POLL', False):
                self.assertFalse(port.poll())
        port.controller.retry_bulk_reads.assert_called_once_with()

    def test_pending_physical_read_does_not_wait_on_the_guest_thread(self):
        ready = Event()
        port = PhonePort.__new__(PhonePort)
        port.bulk_reader = port.bulk_input = None
        port.backend, link = Mock(), Mock()

        def physical_read(*_args, **_kwargs):
            self.assertTrue(ready.wait(timeout=2))
            return b'usb'

        port.backend.invoke.side_effect = physical_read
        try:
            with self.assertRaises(UsbTransferPending):
                port.read_bulk_packet(link, 0x81, 512)
            ready.set()
            self.assertEqual(port.bulk_input.result(timeout=2), b'usb')
            self.assertEqual(port.read_bulk_packet(link, 0x81, 512), b'usb')
            port.backend.invoke.assert_called_once_with(link.device.read, 0x81, 512, timeout=15)
        finally:
            ready.set()
            port.bulk_reader.shutdown()

    def test_five_ignition_shutdowns_release_the_interface_before_reopen(self):
        from concurrent.futures import ThreadPoolExecutor

        physical = Mock()
        for _ in range(5):
            port = PhonePort.__new__(PhonePort)
            port.port = '1-2'
            port.device, port.raw, port.link = Mock(), physical, Mock(device=physical)
            port.controller, port.backend, port.trace = Mock(), Mock(inventory={1: physical}), Mock()
            port.bulk_reader = ThreadPoolExecutor(max_workers=1)
            pending = port.bulk_reader.submit(lambda: b'')
            port.bulk_input = pending
            port.link.close.side_effect = lambda: self.assertTrue(pending.done())
            link = port.link
            port.shutdown()
            self.assertIsNone(port.bulk_reader)
            self.assertIsNone(port.raw)
            self.assertIsNone(port.link)
            self.assertIsNone(port.bulk_input)
            self.assertFalse(port.backend.inventory)
            self.assertEqual(port.next_poll, float('inf'))
            link.close.assert_called_once()
            port.backend.dispose.assert_not_called()
            port.controller.set_cable.assert_called_once_with(False)

    def test_lcd_capture_waits_for_the_complete_guest_blit(self):
        run = WindowedRun.__new__(WindowedRun)
        run.uart = Mock(output=bytearray(b'i30 LCD blit begin\r\n'), trace_limit=1024)
        run.lcd_blit_offset = 0
        run.lcd_blit_serial_length = 0
        run.lcd_blit_active = False
        run.lcd_blit_started = None
        run.boot_started = 0
        run.frame_poll_interval = 0.15
        run.lcd_blits = {'completed': 0, 'deferred_polls': 0, 'sampled_wall_seconds': 0.0}
        run.cpu, run.display = Mock(), Mock()
        run.display.capture_rgb.return_value = ({}, None)
        run.navigation_ready = True
        run.lcd_stats = {'ready': {'polls': 0, 'capture_seconds': 0.0}}
        run.publish_frame()
        run.uart.output.extend(b'i30 LCD blit en')
        run.publish_frame()
        run.display.capture_rgb.assert_not_called()
        run.uart.output.extend(b'd\r\n')
        run.publish_frame()
        run.display.capture_rgb.assert_called_once()
        self.assertEqual(run.lcd_blits['deferred_polls'], 2)
        self.assertEqual(run.lcd_blits['completed'], 1)

    @unittest.skipUnless(av and openssl_path(), 'Requires local PyAV and OpenSSL')
    def test_usb_handoff_completes_tls_video_input_audio_and_stock_priority(self):
        clock = VirtualClock()
        platform = Platform(clock=clock.now, pause=clock.pause)
        with TemporaryDirectory() as directory, test_identity(openssl_path()) as (cert, key, server):
            backend = MockUsb(server, platform, phase3=True, interactive=True, video_packets=synthetic_h264(av))
            link = backend.open_accessory(ACCESSORY)
            link.write(VERSION_REQUEST, 100)
            reported_version = b''.join(link.read(100) for _ in range(3))
            self.assertEqual(reported_version, VERSION_RESPONSE)
            projection = Projection(av, SimpleQueue(), Path(directory) / 'bench')
            projection.ready.set()
            projection.worker = Mock()
            playback, capture = MockPlayback(), MockCapture(platform.clock)
            surface = ProjectionSurface(av, platform.log, projection.publish)
            phase = 0

            def poll():
                nonlocal phase
                if phase == 0 and projection.frame() is not None and surface.host.session.touch_ready:
                    self.assertTrue(projection.frame().startswith(b'P6\n800 480\n255\n'))
                    projection.queue('pointer', 'ACTION_DOWN', 210, 140)
                    projection.queue('key', 'VOICE', True)
                    projection.queue('key', 'VOICE', False)
                    phase = 1
                elif phase == 1 and backend.mic_closed:
                    projection.stock_priority.set()
                    self.assertIsNone(projection.frame())
                    phase = 2
                elif phase == 2:
                    self.assertFalse(surface.host.visible)
                    self.assertTrue(playback.closed)
                    projection.stock_priority.clear()
                    phase = 3
                elif phase == 3 and projection.frame() is not None:
                    phase = 4
                projection.poll_input(surface.host)

            manager = SessionManager(None, mock_client(cert, key), platform, surface, host=surface.host,
                                     audio=AudioMixer(playback), microphone=Microphone(capture),
                                     poll_ui=poll, touch_input=True)
            result = manager.run_connected(link, reported_version, seconds=1)
            self.assertFalse(result.errors)
            self.assertTrue(result.graceful_shutdown)
            self.assertEqual(result.active_sessions, 1)
            self.assertEqual(phase, 4)
            self.assertGreaterEqual(surface.frame_count, 2)
            self.assertEqual(len(backend.touch_reports), 2)
            self.assertEqual(backend.mic_blocks, 3)
            self.assertTrue(playback.closed and capture.closed)
            self.assertIsNone(projection.frame())
            self.assertEqual(backend.closed, 1)

    def test_stopped_receiver_disposes_preopened_link(self):
        link = Mock()
        manager = SessionManager(None, None, Platform(stop_requested=lambda: True), None)
        manager.run_connected(link, VERSION_RESPONSE)
        link.close.assert_called_once_with()
        link.write.assert_not_called()

    def test_invalid_guest_version_does_not_start_tls(self):
        link, tls = Mock(), Mock()
        manager = SessionManager(None, tls, Platform(), None)
        denied_version = VERSION_RESPONSE[:-1] + b'\x01'
        result = manager.run_connected(link, denied_version)
        self.assertEqual(result.active_sessions, 0)
        self.assertTrue(result.errors)
        tls.assert_not_called()
        link.write.assert_not_called()
        link.close.assert_called_once_with()

    @unittest.skipUnless(av and openssl_path(), 'Requires local PyAV and OpenSSL')
    def test_usb_disconnect_restores_the_last_stock_surface(self):
        clock = VirtualClock()
        platform = Platform(clock=clock.now, pause=clock.pause)
        with test_identity(openssl_path()) as (cert, key, server):
            backend = MockUsb(server, platform, ('unplug',), phase3=True, interactive=True,
                              video_packets=synthetic_h264(av))
            playback = MockPlayback()
            frames = []
            surface = ProjectionSurface(av, platform.log, frames.append)
            manager = SessionManager(AoaTransport(backend, PORT, platform), mock_client(cert, key), platform,
                                     surface, host=surface.host, audio=AudioMixer(playback),
                                     microphone=Microphone(MockCapture(platform.clock)), touch_input=True)
            result = manager.run()
            self.assertIn('Mock phone cable unplugged', result.errors)
            self.assertTrue(any(frame is not None for frame in frames))
            self.assertIsNone(frames[-1])
            self.assertFalse(surface.host.visible)
            self.assertEqual(backend.closed, 1)
