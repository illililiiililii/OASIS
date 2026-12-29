"""No physical phone, Bluetooth or ADB calls."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import oasis62_audio as audio

AUDIO = """
Audio Focus stack entries (last is top of stack):
  source:NOT_PUBLIC -- gain: GAIN -- loss: none -- uid: 12345678 -- usage=USAGE_MEDIA flags=0
  source:NOT_PUBLIC -- gain: GAIN -- loss: loss -- uid: 12345678 -- usage=USAGE_MEDIA flags=0
No external focus policy
- STREAM_MUSIC:
  Current: speaker, wired, usb, remote_submix
  Devices: 2 (speaker)
- STREAM_RING:
  Devices: 800 (bt_a2dp)
PlaybackActivityMonitor
  players:
  piid:12345678 deviceId:12345678 state:started usage=USAGE_MEDIA type=NOT_PUBLIC
  piid:12345678 state:paused usage=USAGE_MEDIA type=NOT_PUBLIC
  piid:12345678 state:started usage=USAGE_ASSISTANCE_NAVIGATION_GUIDANCE flags=0
Event log: playback
  piid:12345678 state:started usage=USAGE_MEDIA type=NOT_PUBLIC
"""


class Routes(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)/'events.jsonl'
        self.rows=[dict(event='authenticated',t=100), dict(event='progress58',t=103,
                   wire=[4,9],media=[5,6,7,8,9,10,11]),dict(event='ack',t=104,label='NOT_PUBLIC')]
        self.emit()

    def emit(self):
        self.path.write_bytes(b''.join(json.dumps(x).encode()+b'\n' for x in self.rows))

    def test_route_and_active_state(self):
        self.assertEqual(audio.summarize(AUDIO), dict(music_route=['speaker'],
            players=dict(started=2,media=1,guidance=1),focus=dict(active_focus=1,media_focus=1)))
        for actual,tag in [('bt_a2dp','a2dp'),('usb_device','usb'),('remote_submix','remote_submix')]:
            self.assertEqual(audio.summarize(AUDIO.replace('(speaker)',actual))['music_route'],[tag])
        self.assertTrue(all(x is None for x in audio.summarize('Permission denied').values()))

    def test_nested_device_focus_is_current_only(self):
        stream = """Audio Focus stack entries (last is top of stack):
MultiFocusStack:
size: 3
device: 1
------------------------------
device: 2
  source:PRIVATE -- gain: GAIN -- loss: none -- usage=USAGE_MEDIA flags=0
------------------------------
device: 3
  source:PRIVATE -- gain: GAIN -- loss: loss -- usage=USAGE_MEDIA
No external focus policy
Event log: focus
  source:PRIVATE -- gain: GAIN -- loss: none -- usage=USAGE_MEDIA
"""
        self.assertEqual(audio.summarize(stream)['focus'], dict(active_focus=1, media_focus=1))

    def test_live_ce_only(self):
        self.assertEqual(audio.snapshot(self.path)['event_s'],104)
        self.rows[-1]['event']='end'
        self.emit()
        with self.assertRaises(ValueError):
            audio.snapshot(self.path)
        self.rows=self.rows[1:2]
        self.emit()
        with self.assertRaises(ValueError):
            audio.snapshot(self.path)

    @patch.object(audio.socket,'socket')
    @patch.object(audio.time,'sleep')
    @patch.object(audio,'PINS',{})
    @patch.object(audio,'invoke')
    def test_private_output_and_cleanup(self, invoke, sleep, socket):
        invoke.side_effect=['accessory','','samsung',AUDIO,'']
        report=audio.collect(self.path)
        self.assertEqual(report['before']['aac'],7)
        self.assertEqual(report['after']['wire4'],9)
        self.assertNotIn('12345678',json.dumps(report))
        self.assertNotIn('NOT_PUBLIC',json.dumps(report))
        self.assertEqual(invoke.call_args.args[0][-1],'kill-server')
        invoke.side_effect=['accessory','','samsung',RuntimeError(),'']
        with self.assertRaises(RuntimeError):
            audio.collect(self.path)
        self.assertEqual(invoke.call_args.args[0][-1],'kill-server')
        invoke.side_effect=['accessory','','samsung',AUDIO,AUDIO,'']
        with audio.connected(self.path) as sample:
            self.assertEqual(sample()['android'], sample()['android'])
        self.assertEqual(invoke.call_args.args[0][-1],'kill-server')
        invoke.side_effect=['normal']
        with self.assertRaises(ValueError):
            audio.collect(self.path)
