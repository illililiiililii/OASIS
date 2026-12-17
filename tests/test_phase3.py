import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from i30_receiver.audio import AudioMixer, GUIDANCE, MIC, MUSIC, Microphone, PcmConverter, pcm_bytes, samples
from i30_receiver.integration import ProjectionHost
from i30_receiver.mock import MockPlayback, MockStockUi, VirtualClock, synthetic_h264
from i30_receiver.platform import Platform, quiet
from i30_receiver.protocol import CTL, INPUT_CHANNEL, MIC_CHANNEL, SHARED, VIDEO, ProtocolSession, Stage, ctrl, keycode, media
from i30_receiver import schema
from i30_receiver.transport import Timeout
from i30_receiver.wire import ProtocolError


class Phase3Tests(unittest.TestCase):
    def test_audio_stop_discards_only_its_stream_before_same_session_restart(self):
        for number, kind, other in ((4, 'audio', 'guidance'), (5, 'guidance', 'audio')):
            with self.subTest(kind=kind):
                output = MockPlayback()
                mix = AudioMixer(output)
                session = ProtocolSession(None, None, Platform(), Mock(), quiet, audio=mix)
                session.emit = Mock()
                channel = session.channels[number]
                channel.status, channel.session_id = 'receiving', 77
                for stream in ('audio', 'guidance'):
                    fmt = mix.streams[stream]
                    value = 1000 if stream == 'audio' else 3000
                    mix.push(stream, pcm_bytes([value]) * (fmt.block_bytes() // 2))
                saved_other = bytes(mix.queues[other])
                old_converter = mix.converters[kind]
                stop = schema.message(SHARED + 'Stop')().SerializeToString()
                session.handle_media(number, channel, media('STOP'), stop)
                self.assertEqual(channel.status, 'open')
                self.assertIsNone(channel.session_id)
                self.assertEqual(len(mix.queues[kind]), 0)
                self.assertNotIn(kind, mix.converters)
                self.assertEqual(bytes(mix.queues[other]), saved_other)
                mix.tick(0)
                mix.tick(0.02)
                self.assertEqual(set(samples(output.last)), {1000 if other == 'audio' else 3000})
                setup = schema.message(SHARED + 'Setup')(type=channel.codec).SerializeToString()
                session.handle_media(number, channel, media('SETUP'), setup)
                start = schema.message(SHARED + 'Start')(session_id=77, configuration_index=0).SerializeToString()
                session.handle_media(number, channel, media('START'), start)
                self.assertEqual(channel.session_id, 77)
                fmt = mix.streams[kind]
                mix.push(kind, pcm_bytes([1000]) * (fmt.block_bytes() // 2))
                self.assertIsNot(mix.converters[kind], old_converter)
                self.assertEqual(len(mix.queues[other]), 0)

    def test_video_stop_preserves_audio_queues(self):
        mix = AudioMixer(MockPlayback())
        session = ProtocolSession(None, None, Platform(), Mock(), quiet, audio=mix)
        video = session.channels[3]
        video.status, video.session_id = 'receiving', 9
        mix.push('audio', pcm_bytes([1200]) * (MUSIC.block_bytes() // 2))
        before = bytes(mix.queues['audio'])
        session.handle_media(3, video, media('STOP'), schema.message(SHARED + 'Stop')().SerializeToString())
        self.assertEqual(bytes(mix.queues['audio']), before)
        self.assertIsNone(video.session_id)

    def test_pcm_conversion_keeps_phase_and_bounds_queued_audio(self):
        data = pcm_bytes([1000, 3000, 3000, 6000, -2000, 0] * 200)
        converter = PcmConverter(MUSIC, MIC)
        converted = converter.convert(data[:20]) + converter.convert(data[20:])
        self.assertEqual(converted, PcmConverter(MUSIC, MIC).convert(data))
        self.assertEqual(len(converted), len(data) // 6)
        with self.assertRaises(ProtocolError):
            converter.convert(b'\0')

        output = MockPlayback()
        mix = AudioMixer(output, volume=0.5)
        mix.push('audio', pcm_bytes([8000]) * (MUSIC.block_bytes(200) // 2))
        mix.push('guidance', pcm_bytes([2000]) * (GUIDANCE.block_bytes() // 2))
        self.assertEqual(len(mix.queues['audio']), MUSIC.block_bytes(120))
        self.assertGreater(mix.dropped, 0)
        mix.tick(0)
        self.assertFalse(output.active)
        mix.tick(0.02)
        self.assertEqual(set(samples(output.last)), {2000})
        mix.close()
        self.assertFalse(any(mix.queues.values()))
        self.assertEqual(output.closed, 1)

    def test_microphone_drops_stale_blocks_while_credit_is_exhausted(self):
        class Capture:
            format = MIC
            value = 0
            closed = False

            def start(self):
                pass

            def read(self):
                self.value += 1
                return pcm_bytes([self.value]) * (MIC.rate // 50)

            def close(self):
                self.closed = True

        capture = Capture()
        microphone = Microphone(capture)
        microphone.start()
        for _ in range(10):
            self.assertEqual(microphone.block(send=False), b'')
        self.assertLessEqual(len(microphone.pending), MIC.block_bytes(40))
        self.assertEqual(set(samples(microphone.block(send=True))), {10})
        microphone.close()
        self.assertTrue(capture.closed)
        self.assertEqual(microphone.block(send=True), b'')

    def test_preemption_releases_keys_and_touch_and_preserves_oem_input(self):
        clock = VirtualClock()
        ui = MockStockUi()
        host = ProjectionHost(ui)
        session = ProtocolSession(None, None, Platform(clock=clock.now), None, quiet, touch=True, host=host)
        sent = []
        session.emit = lambda code, body, channel=0, **_: sent.append((channel, body))
        session.stage = Stage.ACTIVE
        session.channels[INPUT_CHANNEL].status = 'bound'
        session.bound_keys = {keycode('MEDIA_NEXT')}
        session.requested_focus = session.video_focus = schema.value(VIDEO + 'VideoFocusMode', 'VIDEO_FOCUS_PROJECTED')
        host.attach(session)
        host.show()
        host.button('VOLUME_UP', True)
        host.button('SEEK_NEXT', True)
        session.pointer('ACTION_DOWN', 30, 30)
        session.pointer('ACTION_MOVED', 40, 40)
        host.preempt('reverse_camera', True)
        host.preempt('vehicle_warning', True)
        host.button('SEEK_NEXT', False)
        host.button('VOLUME_UP', False)
        host.preempt('reverse_camera', False)
        self.assertFalse(host.show())
        host.preempt('vehicle_warning', False)
        session.tick()
        self.assertTrue(host.show())
        self.assertEqual(ui.buttons, [('VOLUME_UP', True, False), ('VOLUME_UP', False, False)])
        reports = [report for channel, report in sent if channel == INPUT_CHANNEL]
        self.assertEqual([key.down for report in reports for key in report.key_event.keys], [True, False])
        self.assertEqual([report.touch_event.action for report in reports if report.HasField('touch_event')], [0, 2, 1])
        self.assertEqual(sorted(set(report.timestamp for report in reports)), [report.timestamp for report in reports])

    def test_rear_preemption_releases_local_audio_before_transport_failure(self):
        ui = MockStockUi()
        host = ProjectionHost(ui)
        order = []
        playback = Mock()
        microphone = Mock()
        playback.close.side_effect = lambda: order.append('playback closed')
        microphone.close.side_effect = lambda: order.append('microphone closed')
        session = ProtocolSession(None, None, Platform(clock=VirtualClock().now), None, quiet,
                                  host=host, audio=playback, microphone=microphone)
        session.stage = Stage.ACTIVE
        session.audio_focused = True
        session.channels[MIC_CHANNEL].session_id = 1
        session.held_keys.add(keycode('MEDIA_NEXT'))

        def fail_to_send(*args, **kwargs):
            order.append('USB send failed')
            raise Timeout('USB write timed out', native_error=121)

        session.emit = fail_to_send
        host.attach(session)
        self.assertTrue(host.show())
        with self.assertRaises(Timeout):
            host.preempt('reverse_camera', True)
        self.assertFalse(host.visible)
        self.assertFalse(session.audio_focused)
        self.assertIsNone(session.channels[MIC_CHANNEL].session_id)
        self.assertEqual(order, ['microphone closed', 'playback closed', 'USB send failed'])

    def test_rear_preemption_still_releases_playback_if_capture_close_fails(self):
        host = ProjectionHost(MockStockUi())
        playback, microphone = Mock(), Mock()
        microphone.close.side_effect = OSError('capture close failed')
        session = ProtocolSession(None, None, Platform(clock=VirtualClock().now), None, quiet,
                                  host=host, audio=playback, microphone=microphone)
        session.stage = Stage.ACTIVE
        session.audio_focused = True
        session.channels[MIC_CHANNEL].session_id = 1
        session.emit = Mock()
        host.attach(session)
        self.assertTrue(host.show())
        with self.assertRaisesRegex(OSError, 'capture close failed'):
            host.preempt('reverse_camera', True)
        playback.close.assert_called_once_with()
        session.emit.assert_not_called()
        self.assertFalse(host.visible)

    def test_local_shutdown_releases_audio_before_a_failed_input_release(self):
        host = ProjectionHost(MockStockUi())
        playback, microphone = Mock(), Mock()
        session = ProtocolSession(None, None, Platform(clock=VirtualClock().now), None, quiet,
                                  host=host, audio=playback, microphone=microphone)
        session.stage = Stage.ACTIVE
        session.audio_focused = True
        session.channels[MIC_CHANNEL].session_id = 1
        session.held_keys.add(keycode('MEDIA_NEXT'))
        session.emit = Mock(side_effect=Timeout('USB write timed out', native_error=121))
        host.attach(session)
        self.assertTrue(host.show())

        with self.assertRaises(Timeout):
            session.shutdown()
        microphone.close.assert_called_once_with()
        playback.close.assert_called_once_with()
        self.assertFalse(session.audio_focused)
        self.assertFalse(host.visible)
        session.emit.assert_called_once()

    def test_peer_shutdown_releases_audio_even_if_the_response_write_fails(self):
        host = ProjectionHost(MockStockUi())
        playback, microphone = Mock(), Mock()
        session = ProtocolSession(None, None, Platform(clock=VirtualClock().now), None, quiet,
                                  host=host, audio=playback, microphone=microphone)
        session.stage = Stage.ACTIVE
        session.audio_focused = True
        session.channels[MIC_CHANNEL].session_id = 1
        host.attach(session)
        self.assertTrue(host.show())
        reason = schema.value(CTL + 'ByeByeReason', 'USER_SELECTION')
        request = schema.message(CTL + 'ByeByeRequest')(reason=reason)

        def fail_response(code, _body):
            self.assertEqual(code, ctrl('BYEBYE_RESPONSE'))
            microphone.close.assert_called_once_with()
            playback.close.assert_called_once_with()
            self.assertFalse(host.visible)
            raise Timeout('USB write timed out', native_error=121)

        session.emit = Mock(side_effect=fail_response)
        with self.assertRaises(Timeout):
            session.handle_control(ctrl('BYEBYE_REQUEST'), request.SerializeToString())
        self.assertFalse(session.graceful)
        self.assertFalse(session.audio_focused)
        session.emit.assert_called_once()

    def test_peer_shutdown_acknowledges_even_if_local_audio_cleanup_fails(self):
        playback = Mock()
        playback.close.side_effect = OSError('playback could not close')
        session = ProtocolSession(None, None, Platform(), None, quiet, audio=playback)
        session.stage = Stage.ACTIVE
        session.emit = Mock()
        reason = schema.value(CTL + 'ByeByeReason', 'USER_SELECTION')
        request = schema.message(CTL + 'ByeByeRequest')(reason=reason)

        with self.assertRaisesRegex(OSError, 'playback could not close'):
            session.handle_control(ctrl('BYEBYE_REQUEST'), request.SerializeToString())
        self.assertEqual(session.emit.call_args.args[0], ctrl('BYEBYE_RESPONSE'))
        session.emit.assert_called_once()
        self.assertEqual(session.stage, Stage.CLOSED)

    def test_crossed_shutdown_replies_without_repeating_local_cleanup(self):
        playback = Mock()
        session = ProtocolSession(None, None, Platform(), None, quiet, audio=playback)
        session.stage = Stage.ACTIVE
        session.emit = Mock()
        reason = schema.value(CTL + 'ByeByeReason', 'USER_SELECTION')
        request = schema.message(CTL + 'ByeByeRequest')(reason=reason)

        session.shutdown()
        self.assertEqual(session.stage, Stage.CLOSING)
        session.handle_control(ctrl('BYEBYE_REQUEST'), request.SerializeToString())
        self.assertEqual([call.args[0] for call in session.emit.call_args_list],
                         [ctrl('BYEBYE_REQUEST'), ctrl('BYEBYE_RESPONSE')])
        playback.close.assert_called_once_with()
        self.assertTrue(session.graceful)
        self.assertEqual(session.stage, Stage.CLOSED)

    def test_packaged_mock_reconnect_restores_resources_then_captures_again(self):
        result = subprocess.run([sys.executable, str(ROOT / 'build/i30-receiver.pyz'), 'mock', '--phase3',
                                 '--scenario', 'unplug', '--reconnect', '--tap', '300', '230'],
                                capture_output=True, text=True, timeout=25)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        summary = json.loads(result.stdout.splitlines()[-1])
        self.assertEqual(summary['active_sessions'], 2)
        self.assertEqual(summary['mock_links_closed'], 2)
        self.assertEqual(summary['mock_capture_releases'], 2)
        self.assertEqual(summary['mock_mic_blocks'], 3)
        self.assertEqual(summary['mock_ui_restores'], 3)
        self.assertEqual(summary['mock_oem_button_events'], 2)
        self.assertTrue(summary['mock_audio_mixed'])

    def test_pc_window_decodes_and_restores_stock(self):
        try:
            import av
            from tkinter import TclError
            from i30_receiver.display_pc import ProjectionWindow
        except ImportError as exc:
            self.skipTest(str(exc))
        try:
            window = ProjectionWindow(quiet, av, lambda: None)
        except TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(window.root.destroy)
        window.root.withdraw()
        host = window.host = ProjectionHost(window)
        self.assertFalse(host.show())
        window.channel(3, 'video', 'receiving')
        for packet in synthetic_h264(av):
            window.packet(3, 'video', 1, packet)
        self.assertTrue(host.show())
        self.assertEqual((window.image.width(), window.image.height()), (800, 480))
        window.queue('select', False)
        window.poll()
        self.assertFalse(host.visible)
        self.assertIsNone(window.image)


if __name__ == '__main__':
    unittest.main()
