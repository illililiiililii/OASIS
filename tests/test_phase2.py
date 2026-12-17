"""PC receiver tests. The adversarial inputs remain entirely local."""

from contextlib import ExitStack
import gc
import json
from pathlib import Path
import shutil
import subprocess
import sys
from threading import Event
import tracemalloc
import unittest
from unittest.mock import Mock, call

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from i30_receiver import schema
from i30_receiver.mock import MockUsb, PORT, VirtualClock, mock_client, test_identity
from i30_receiver.platform import DiagnosticSink, Platform, quiet
from i30_receiver.probe import probe
from i30_receiver.protocol import ProtocolSession, Stage, ctrl, version_request, version_response
from i30_receiver.session import SessionManager, State
from i30_receiver.tls import client_context
from i30_receiver.transport import (AccessoryIdentity, AoaTransport, ConnectionCancelled, Device, Disconnected,
                                    InterfaceNotReady, Timeout, TransportError, request_aoa)
from i30_receiver.wire import (BULK, ENCRYPTED, FIRST, LAST, Frame, FrameReader, Message,
                               ProtocolError, Reassembler, encode)


class WireTests(unittest.TestCase):
    def test_real_request_wire_vector(self):
        self.assertEqual(list(encode(version_request())), [bytes.fromhex("00 03 00 06 00 01 00 01 00 06")])

    def test_version_response_lengths_status_and_options(self):
        base = bytes.fromhex("00 01 00 07 00 00")
        options = bytes.fromhex("0a0d0a0b08c03e10e80718c8012005")

        def response(payload):
            return Message(0, 0, ctrl("VERSION_RESPONSE"), payload)

        self.assertEqual(version_response(response(base)), (1, 7))
        self.assertEqual(version_response(response(base[:2] + b"\x00\x06" + base[4:])), (1, 6))
        self.assertEqual(version_response(response(base + options)), (1, 7))
        bad = {
            "truncated": base[:5],
            "overlength": base + b"\x0a\x40" + bytes(63),
            "failure status": base[:4] + b"\x00\x01",
            "unsupported major": b"\x00\x02" + base[2:],
            "unsupported minor": base[:4] + b"\x00\x08\x00\x00",
            "unknown option": base + b"\x12\x00",
            "truncated option": base + b"\x0a\x05\x08\x01",
        }
        for name, payload in bad.items():
            with self.subTest(name=name), self.assertRaises(ProtocolError):
                version_response(response(payload))

    def test_extended_version_response_keeps_next_frame_boundary(self):
        base = bytes.fromhex("00 01 00 07 00 00")
        options = bytes.fromhex("0a0d0a0b08c03e10e80718c8012005")
        message = Message(0, 0, ctrl("VERSION_RESPONSE"), base + options)
        wire = b"".join(encode(message)) + bytes.fromhex("00 03 00 01 ff")
        frames = list(FrameReader().feed(wire))
        self.assertEqual([frame.payload for frame in frames],
                         [b"\x00\x02" + base + options, b"\xff"])

        tls = Mock(handshake=lambda *_: b"", ready=False)
        receiver = ProtocolSession(lambda *_: None, lambda: tls, Platform(),
                                   DiagnosticSink(quiet), lambda *_: None)
        receiver.feed(b"".join(encode(message)))
        self.assertEqual(receiver.stage, Stage.TLS)

        receiver = ProtocolSession(lambda *_: None, lambda: self.fail("unexpected TLS start"),
                                   Platform(), DiagnosticSink(quiet), lambda *_: None)
        with self.assertRaisesRegex(ProtocolError, "single frame"):
            receiver.feed(b"".join(encode(Message(0, 0, ctrl("VERSION_RESPONSE"), base), fragment_size=2)))

    def test_interleaved_channels_and_one_byte_reads(self):
        a = Message(3, 0, 0x8000, b"abcdef")
        b = Message(4, 0, 0x8001, b"wxyz")
        chunks = list(encode(a, fragment_size=4))
        wire = b"".join([chunks[0], *encode(b), *chunks[1:]])
        reader, assembler = FrameReader(), Reassembler()
        output = []
        for byte in wire:
            for frame in reader.feed(bytes([byte])):
                message = assembler.push(frame, frame.payload)
                if message:
                    output.append(message)
        self.assertEqual(output, [b, a])
        self.assertEqual(assembler.reserved, 0)
        self.assertEqual(len(reader.buffer), 0)

    def test_zero_oversize_unrecognized_flags_and_total(self):
        for wire in ("00 03 00 00", "00 03 ff ff", "00 83 00 02", "00 01 00 02 ff ff ff ff 00 01"):
            with self.subTest(wire=wire), self.assertRaises(ProtocolError):
                list(FrameReader().feed(bytes.fromhex(wire)))

    def test_orphan_last_and_truncated_declared_message(self):
        assembler = Reassembler()
        with self.assertRaises(ProtocolError):
            assembler.push(Frame(2, LAST, b"x"), b"x")
        assembler.push(Frame(2, FIRST, b"ab", 8), b"ab")
        with self.assertRaises(ProtocolError):
            assembler.push(Frame(2, LAST, b"x"), b"x")

    def test_reservation_cap(self):
        assembler = Reassembler()
        for channel in range(2):
            assembler.push(Frame(channel, FIRST, b"ab", 2 * 1024 * 1024), b"ab")
        with self.assertRaisesRegex(ProtocolError, "budget"):
            assembler.push(Frame(2, FIRST, b"ab", 8), b"ab")

    def test_corrupt_protobuf_and_missing_required_field(self):
        for wire in (b"\xff", b""):
            with self.subTest(wire=wire), self.assertRaises(ProtocolError):
                schema.parse(schema.CTL + "PingRequest", wire)
        self.assertEqual(schema.parse(schema.CTL + "PingRequest", b"\x08\x2a").timestamp, 42)

    def test_bad_handshake_messages_never_activate(self):
        for flags, code, payload in ((0, ctrl("AUTH_COMPLETE"), b"\x08\x00"),
                                     (0, ctrl("VERSION_RESPONSE"), b"\x00"),
                                     (0, ctrl("VERSION_RESPONSE"), bytes.fromhex("00 01 00 06 ff ff"))):
            receiver = ProtocolSession(lambda *_: None, lambda: self.fail("unexpected TLS start"),
                                       Platform(), DiagnosticSink(quiet), lambda *_: None)
            with self.assertRaises(ProtocolError):
                receiver.handle(Message(0, flags, code, payload))
            self.assertEqual(receiver.stage, Stage.VERSION)
        receiver = ProtocolSession(lambda *_: None, lambda: None,
                                   Platform(), DiagnosticSink(quiet), lambda *_: None)
        with self.assertRaisesRegex(ProtocolError, "before TLS"):
            receiver.feed(bytes((0, BULK | ENCRYPTED, 0, 2, 0, 5)))


class SessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        openssl = shutil.which("openssl") or r"C:\Program Files\Git\usr\bin\openssl.exe"
        if not Path(openssl).is_file():
            raise RuntimeError("OpenSSL CLI required to generate isolated test identity")
        cls.stack = ExitStack()
        cls.addClassCleanup(cls.stack.close)
        cls.cert, cls.key, cls.server = cls.stack.enter_context(test_identity(Path(openssl)))

    def simulate(self, scenarios=("ok",), events=None, client=None, seconds=8, tap=None):
        timer = VirtualClock()
        logger = quiet if events is None else lambda event, **attrs: events.append((event, attrs))
        platform = Platform(logger, timer.now, timer.pause)
        backend = MockUsb(self.server, platform, scenarios, tap=tap)
        transport = AoaTransport(backend, PORT, platform)
        manager = SessionManager(transport, client or mock_client(self.cert, self.key), platform,
                                 DiagnosticSink(logger), timeout_seconds=0.7,
                                 ping_seconds=0.5, pong_seconds=0.4, tap=tap)
        result = manager.run(len(scenarios), seconds)
        self.assertEqual(manager.state, State.DISCONNECTED)
        self.assertEqual(backend.claimed, backend.closed)
        self.assertFalse(backend.scenarios)
        return result, backend

    def test_encrypted_tap_is_sent_once_and_survives_reconnect(self):
        events = []
        result, backend = self.simulate(("unplug", "ok"), events, seconds=1.2, tap=(44, 440))
        self.assertEqual(result.taps_sent, 1)
        self.assertTrue(result.graceful_shutdown)
        self.assertEqual([kind for kind, _ in backend.touch_reports], ["ACTION_DOWN", "ACTION_UP"])
        self.assertEqual([details for event, details in events if event == "touch_sent"], [{"x": 44, "y": 440}])

    def test_touch_waits_for_authenticated_session(self):
        client = client_context(self.cert, "wrong.local", None, self.cert, self.key)
        result, backend = self.simulate(client=client, tap=(44, 440))
        self.assertEqual(result.taps_sent, 0)
        self.assertEqual(backend.touch_reports, [])

    def test_rejects_out_of_bounds_tap(self):
        with self.assertRaisesRegex(ValueError, "inside 800x480"):
            self.simulate(tap=(800, 0))

    def test_tap_at_center_and_all_four_corners(self):
        for point in ((400, 240), (0, 0), (799, 0), (0, 479), (799, 479)):
            with self.subTest(point=point):
                result, backend = self.simulate(tap=point, seconds=1)
                self.assertEqual(result.errors, [])
                self.assertEqual(result.taps_sent, 1)
                self.assertEqual(len(backend.touch_reports), 2)

    def test_active_session_and_both_media_channels(self):
        events = []
        result, backend = self.simulate(events=events, seconds=1.2)
        states = [row["state"] for event, row in events if event == "state"]
        self.assertEqual(states, ["Disconnected", "DeviceDetected", "Negotiating", "Connected",
                                  "SessionActive", "Disconnected"])
        self.assertEqual(result.errors, [])
        self.assertEqual(result.active_sessions, 1)
        self.assertTrue(result.graceful_shutdown)
        tls, = [fields for event, fields in events if event == "tls_authenticated"]
        self.assertEqual(tls["version"], "TLSv1.2")
        self.assertTrue(tls["cipher"])
        self.assertEqual(backend.media_acks, 2)
        self.assertEqual(backend.peer_pongs, 1)
        self.assertEqual([item[0] for item in backend.requests], [51, 52, 52, 52, 52, 53])
        self.assertEqual(backend.released, 1)
        self.assertTrue(any(a.get("code") == ctrl("PING_REQUEST") and a["direction"] == "out" for _, a in events))

    def test_usb_unplug_and_reconnect(self):
        events = []
        result, backend = self.simulate(("unplug", "ok"), events, seconds=1.2)
        self.assertEqual(result.active_sessions, 2)
        self.assertTrue(result.graceful_shutdown)
        self.assertIn("unplugged", result.errors[0])
        states = [row["state"] for event, row in events if event == "state"]
        self.assertIn("Reconnecting", states)
        self.assertEqual(backend.closed, 2)

    def test_negotiation_and_keepalive_timeouts(self):
        for scenario, match in (("silent", "version deadline"), ("no-pong", "Keepalive response")):
            with self.subTest(scenario=scenario):
                result, _ = self.simulate((scenario,), seconds=2)
                self.assertIn(match, result.errors[0])
                self.assertFalse(result.graceful_shutdown)

    def test_malformed_frame_reconnects_cleanly(self):
        result, _ = self.simulate(("bad-frame", "ok"), seconds=1.2)
        self.assertIn("Invalid frame flags", result.errors[0])
        self.assertTrue(result.graceful_shutdown)

    def test_aoa_reenumeration_timeout_releases_control_handle(self):
        timer = VirtualClock()
        platform = Platform(clock=timer.now, pause=timer.pause)
        backend = MockUsb(self.server, platform, never_reenumerate=True)
        transport = AoaTransport(backend, PORT, platform, reenumerate_seconds=0.5)
        with self.assertRaisesRegex(Timeout, "reenumerate"):
            transport.connect(transport.detect())
        self.assertEqual((backend.released, backend.claimed), (1, 0))

    def test_no_device_on_selected_port_sends_nothing(self):
        clock = VirtualClock()
        platform = Platform(clock=clock.now, pause=clock.pause)
        backend = MockUsb(self.server, platform)
        transport = AoaTransport(backend, "1-99", platform)
        with self.assertRaises(Timeout):
            probe(transport, platform)
        self.assertEqual((backend.requests, backend.claimed), ([], 0))

    def test_aoa_waits_for_driver_after_reenumeration(self):
        class SlowInterfaceUsb(MockUsb):
            open_attempts = 0

            def open_accessory(self, device):
                self.open_attempts += 1
                if self.open_attempts == 1:
                    raise InterfaceNotReady("WinUSB is still starting")
                return super().open_accessory(device)

        timer = VirtualClock()
        platform = Platform(clock=timer.now, pause=timer.pause)
        backend = SlowInterfaceUsb(self.server, platform)
        transport = AoaTransport(backend, PORT, platform)
        self.assertEqual(probe(transport, platform), (1, 7))
        self.assertEqual((backend.open_attempts, backend.released, backend.closed), (2, 1, 1))

    def test_already_aoa_waits_for_a_fresh_port_inventory_without_switching_usb_mode(self):
        clock = VirtualClock()
        backend = Mock()
        original = Device(PORT, 0x18d1, 0x2d01, 6)
        reappeared = Device(PORT, 0x18d1, 0x2d01, 7)
        another_port = Device('1-99', 0x18d1, 0x2d01, 9)
        opened = Mock()
        backend.devices.side_effect = ([original], [another_port], [another_port, reappeared])
        backend.open_accessory.side_effect = (InterfaceNotReady('old interface unavailable'), opened)
        transport = AoaTransport(backend, PORT, Platform(clock=clock.now, pause=clock.pause))

        self.assertIs(transport.connect(transport.detect()), opened)
        self.assertEqual(backend.open_accessory.call_args_list, [call(original), call(reappeared)])
        backend.control_in.assert_not_called()
        backend.control_out.assert_not_called()
        backend.release_control.assert_not_called()

    def test_already_aoa_retry_is_bounded_when_the_interface_never_becomes_ready(self):
        clock = VirtualClock()
        backend = Mock()
        accessory = Device(PORT, 0x18d1, 0x2d01, 6)
        backend.devices.return_value = [accessory]
        final_error = Disconnected('driver withdrew the interface')
        backend.open_accessory.side_effect = final_error
        transport = AoaTransport(backend, PORT, Platform(clock=clock.now, pause=clock.pause),
                                 reenumerate_seconds=0.25)

        started = clock.now()
        with self.assertRaisesRegex(Timeout, 'data interface did not become ready') as failure:
            transport.connect(transport.detect())
        self.assertIs(failure.exception.__cause__, final_error)
        self.assertGreaterEqual(clock.now() - started, 0.25)
        self.assertLess(clock.now() - started, 0.35)
        self.assertGreater(backend.open_accessory.call_count, 1)
        backend.control_out.assert_not_called()

    def test_mass_storage_marked_as_aoa_is_never_opened(self):
        backend = Mock()
        device = Device(PORT, 0x18d1, 0x2d01, 6, mass_storage=True)
        transport = AoaTransport(backend, PORT, Platform())
        with self.assertRaisesRegex(TransportError, 'mass-storage'):
            transport.connect(device)
        backend.open_accessory.assert_not_called()
        backend.control_out.assert_not_called()

    def test_already_aoa_retry_rejects_mass_storage_on_the_same_port(self):
        clock = VirtualClock()
        backend = Mock()
        original = Device(PORT, 0x18d1, 0x2d01, 6)
        storage = Device(PORT, 0x18d1, 0x2d01, 7, mass_storage=True)
        backend.devices.return_value = [storage]
        backend.open_accessory.side_effect = InterfaceNotReady('old interface unavailable')
        transport = AoaTransport(backend, PORT, Platform(clock=clock.now, pause=clock.pause))
        with self.assertRaisesRegex(TransportError, 'mass-storage'):
            transport.connect(original)
        backend.open_accessory.assert_called_once_with(original)
        backend.control_out.assert_not_called()

    def test_user_cancellation_while_waiting_for_aoa_driver_is_not_a_connection_error(self):
        clock = VirtualClock()
        started = clock.now()
        platform = Platform(clock=clock.now, pause=clock.pause,
                            stop_requested=lambda: clock.now() - started >= 0.09)
        backend = Mock()
        backend.devices.return_value = [Device(PORT, 0x18d1, 0x2d01, 6)]
        backend.open_accessory.side_effect = InterfaceNotReady('driver still starting')
        tls = Mock()
        manager = SessionManager(AoaTransport(backend, PORT, platform), tls, platform, DiagnosticSink(quiet))

        result = manager.run(attempts=2)
        self.assertEqual((result.attempts, result.active_sessions, result.errors), (1, 0, []))
        self.assertEqual(manager.state, State.DISCONNECTED)
        backend.control_out.assert_not_called()
        tls.assert_not_called()

    def test_cancelled_aoa_open_closes_the_late_link_without_sending_version(self):
        for retry in (False, True):
            with self.subTest(retry=retry):
                stop = Event()
                clock = VirtualClock()
                platform = Platform(clock=clock.now, pause=clock.pause, stop_requested=stop.is_set)
                backend = Mock()
                backend.devices.return_value = [Device(PORT, 0x18d1, 0x2d01, 6)]
                link = Mock()
                tls = Mock()

                def open_link(_device):
                    if retry and backend.open_accessory.call_count == 1:
                        raise InterfaceNotReady('driver still starting')
                    stop.set()
                    return link

                backend.open_accessory.side_effect = open_link
                manager = SessionManager(AoaTransport(backend, PORT, platform), tls, platform, DiagnosticSink(quiet))
                result = manager.run(attempts=2)
                self.assertEqual((result.attempts, result.active_sessions, result.errors), (1, 0, []))
                link.close.assert_called_once_with()
                link.write.assert_not_called()
                backend.control_out.assert_not_called()
                tls.assert_not_called()

    def test_cancelled_probe_closes_the_link_before_sending_version(self):
        stop = Event()
        platform = Platform(stop_requested=stop.is_set)
        backend = Mock()
        backend.devices.return_value = [Device(PORT, 0x18d1, 0x2d01, 6)]
        link = Mock()

        def open_link(_device):
            stop.set()
            return link

        backend.open_accessory.side_effect = open_link
        with self.assertRaises(ConnectionCancelled):
            probe(AoaTransport(backend, PORT, platform), platform)
        link.close.assert_called_once_with()
        link.write.assert_not_called()

    def test_nonretryable_open_failure_is_reported_even_if_the_user_also_cancels(self):
        stop = Event()
        clock = VirtualClock()
        platform = Platform(clock=clock.now, pause=clock.pause, stop_requested=stop.is_set)
        backend = Mock()
        backend.devices.return_value = [Device(PORT, 0x18d1, 0x2d01, 6)]

        def open_link(_device):
            stop.set()
            raise TransportError('invalid accessory configuration')

        backend.open_accessory.side_effect = open_link
        manager = SessionManager(AoaTransport(backend, PORT, platform), Mock(), platform, DiagnosticSink(quiet))
        result = manager.run(attempts=2)
        self.assertEqual(result.attempts, 1)
        self.assertEqual(result.errors, ['invalid accessory configuration'])

    def test_stop_during_aoa_control_skips_remaining_strings_and_start(self):
        device = Device(PORT, 0x04e8, 0x6860, 3)
        for completed_strings in (0, 1, len(tuple(AccessoryIdentity().strings()))):
            with self.subTest(completed_strings=completed_strings):
                stop = Event()
                backend = Mock()
                clock = VirtualClock()
                platform = Platform(clock=clock.now, pause=clock.pause, stop_requested=stop.is_set)

                def read_protocol(*_):
                    if completed_strings == 0:
                        stop.set()
                    return b'\x02\x00'

                def write_control(_device, request, index, _data, _timeout):
                    if request == 52 and index + 1 == completed_strings:
                        stop.set()

                backend.control_in.side_effect = read_protocol
                backend.control_out.side_effect = write_control
                transport = AoaTransport(backend, PORT, platform)
                with self.assertRaises(ConnectionCancelled):
                    transport.connect(device)
                self.assertEqual([(args[1], args[2]) for args, _ in backend.control_out.call_args_list],
                                 [(52, index) for index in range(completed_strings)])
                backend.release_control.assert_called_once_with(device)
                backend.devices.assert_not_called()
                backend.open_accessory.assert_not_called()

    def test_aoa_start_disconnect_still_releases_control(self):
        device = Device(PORT, 0x04e8, 0x6860, 3)
        backend = Mock()
        backend.control_in.return_value = b'\x02\x00'

        def write_control(_device, request, *_):
            if request == 53:
                raise Disconnected('device reenumerated after START')

        backend.control_out.side_effect = write_control
        self.assertEqual(request_aoa(backend, device, AccessoryIdentity()), 2)
        backend.release_control.assert_called_once_with(device)

    def test_aoa_request_failure_keeps_its_class_and_cause_when_release_also_fails(self):
        device = Device(PORT, 0x04e8, 0x6860, 3)
        backend = Mock()
        driver_error = OSError('driver request failed')
        request_error = Timeout('AOA query timed out', native_error=121)
        request_error.__cause__ = driver_error
        backend.control_in.side_effect = request_error
        backend.release_control.side_effect = TransportError('release failed')

        with self.assertRaises(Timeout) as failure:
            request_aoa(backend, device, AccessoryIdentity())
        self.assertIs(failure.exception.__cause__, driver_error)
        self.assertEqual(failure.exception.native_error, 121)
        self.assertIn('release failed', ' '.join(failure.exception.__notes__))
        backend.release_control.assert_called_once_with(device)
        backend.control_out.assert_not_called()

    def test_aoa_control_release_failure_is_not_treated_as_a_clean_stop(self):
        device = Device(PORT, 0x04e8, 0x6860, 3)
        backend = Mock()
        backend.control_in.return_value = b'\x02\x00'
        backend.release_control.side_effect = TransportError('release failed')

        with self.assertRaisesRegex(TransportError, 'release failed') as failure:
            request_aoa(backend, device, AccessoryIdentity(),
                        stop_requested=lambda: backend.control_in.called)
        self.assertNotIsInstance(failure.exception, ConnectionCancelled)
        backend.release_control.assert_called_once_with(device)
        backend.control_out.assert_not_called()

    def test_session_reports_control_request_and_release_failures_together(self):
        device = Device(PORT, 0x04e8, 0x6860, 3)
        platform = Platform()
        backend = Mock()
        backend.devices.return_value = [device]
        backend.control_in.side_effect = Timeout('protocol query timed out', native_error=121)
        backend.release_control.side_effect = TransportError('release failed')
        manager = SessionManager(AoaTransport(backend, PORT, platform), Mock(), platform, DiagnosticSink(quiet))

        result = manager.run()
        self.assertEqual(result.errors, ['protocol query timed out\nUSB control handle release also failed: release failed'])
        backend.release_control.assert_called_once_with(device)

    def test_probe_is_not_a_tls_session(self):
        clock = VirtualClock()
        platform = Platform(clock=clock.now, pause=clock.pause)
        backend = MockUsb(self.server, platform)
        version = probe(AoaTransport(backend, PORT, platform), platform)
        self.assertEqual(version, (1, 7))
        self.assertEqual((backend.claimed, backend.closed, backend.media_acks), (1, 1, 0))

    def test_bad_certificate_pin_and_name_fail_closed(self):
        for client, message in (
                (client_context(self.cert, None, "00" * 32, self.cert, self.key), "fingerprint does not match"),
                (client_context(self.cert, "wrong.local", None, self.cert, self.key),
                 r"peer certificate verification failed \(\d+\): .*mismatch")):
            result, _ = self.simulate(client=client)
            self.assertEqual(result.active_sessions, 0)
            self.assertRegex(result.errors[0], message)

    def test_repeated_sessions_release_python_allocations(self):
        identity = mock_client(self.cert, self.key)
        for _ in range(3):
            self.simulate(client=identity, seconds=1)
        tracemalloc.start()
        try:
            for _ in range(5):
                self.simulate(client=identity, seconds=1)
            gc.collect()
            baseline = tracemalloc.get_traced_memory()[0]
            for _ in range(35):
                self.simulate(client=identity, seconds=1)
            gc.collect()
            retained, peak = tracemalloc.get_traced_memory()
            self.assertLess(retained - baseline, 128 * 1024)
            self.assertLess(peak, 4 * 1024 * 1024)
        finally:
            tracemalloc.stop()

    def test_packaged_cli_timeout_exit_code(self):
        build = Path(__file__).resolve().parents[1] / "build/i30-receiver.pyz"
        if not build.is_file():
            self.skipTest("Build the zipapp first to test its entry point")
        run = subprocess.run([sys.executable, str(build), "mock", "--scenario", "no-pong"],
                             capture_output=True, text=True, timeout=25)
        self.assertEqual(run.returncode, 1, run.stderr)
        report = json.loads(run.stdout.splitlines()[-1])
        self.assertEqual(report["source"], "mock")
        self.assertEqual(report["errors"], ["Keepalive response deadline expired"])


if __name__ == "__main__":
    unittest.main()
