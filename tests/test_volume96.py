"""Read-only PC meter diagnostics. Synthetic control state, no audio devices."""
from threading import Lock,Event
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock,patch

from oasis92_levels import Monitor,Protected,VolumeNotice,identity,signals
from test_output92 import volume,session


class Control(TestCase):
    def test_source_uses_selected_order(self):
        for lane in range(3):
            for mute,value,reason in [(True,1,'mute'),(True,0,'mute'),(False,0,'zero'),
                                      (False,-1,'invalid'),(False,1.01,'invalid'),(False,float('nan'),'invalid')]:
                bt=session(12,'A2DP','b')
                ce=session(15,'','c')
                out=SimpleNamespace(id='e',EndpointVolume=volume())
                target,attr=[(bt,'SimpleAudioVolume'),(ce,'SimpleAudioVolume'),(out,'EndpointVolume')][lane]
                setattr(target,attr,volume(mute,value))
                with self.assertRaises(Protected) as caught:
                    identity(out,(bt,ce))
                self.assertEqual(str(caught.exception),'protected output')
                self.assertEqual(caught.exception.notice,VolumeNotice(lane,reason))
                setattr(target,attr,volume())
                self.assertEqual(identity(out,(bt,ce)),('e','b','c'))

    def test_stop_on_first_protected_control(self):
        pair=(Mock(),Mock())
        pair[0].SimpleAudioVolume.GetMasterVolume.side_effect=AssertionError
        master=SimpleNamespace(id='e',EndpointVolume=volume(True))
        with self.assertRaises(Protected) as caught:
            identity(master,pair)
        self.assertEqual(caught.exception.notice,VolumeNotice(2,'mute'))
        self.assertFalse(any(p.mock_calls for p in pair))

    def test_protected_samples_clear_earlier_hits_and_expire(self):
        m=Monitor.__new__(Monitor)
        m.pending=None
        m.stop=Event()
        m.guard=Lock()
        m.rows=m.trace=()
        hit=signals([(1,0,1)]*20)
        ok=(hit,(5,)*20,((1,(5,)*20),))
        notice=VolumeNotice(0,'mute')
        m.publish(ok)
        self.assertEqual(m.poll(),hit)
        m.publish(notice)
        with self.assertRaises(Protected) as error:
            m.poll()
        self.assertEqual(error.exception.notice,notice)
        self.assertFalse(m.rows or m.trace)
        with patch('oasis92_levels.monotonic',side_effect=(0,4)):
            m.publish(notice)
            with self.assertRaisesRegex(ValueError,'expired observation'):
                m.poll()
        m.publish(ok)
        self.assertEqual(m.poll(),hit)
        m.close()
        self.assertIsNone(m.poll())

    def test_protection_at_window_end_discards_partial_and_history(self):
        from oasis92_levels import Window
        meters=[Mock() for _ in range(3)]
        for meter in meters:
            meter.GetPeakValue.return_value=.2
        observer=Window(None,None)
        notice=VolumeNotice(0,'mute')
        with patch('oasis92_levels.open_meters',return_value=('first',meters)), \
             patch('oasis92_levels.current',side_effect=[('first',None,None),Protected(notice),('first',None,None)]), \
             patch('oasis92_levels.monotonic',side_effect=(0,1,1,2,3)):
            for run in range(3):
                for i in range(19):
                    self.assertIsNone(observer.poll())
                if run==1:
                    with self.assertRaises(Protected) as caught:
                        observer.poll()
                    self.assertEqual(caught.exception.notice,notice)
                    self.assertFalse(observer.trace or observer.samples or observer.recent.rows)
                    self.assertIsNone(observer.meters)
                else:
                    self.assertEqual(observer.poll()['both_out'],20)
                    self.assertEqual(len(observer.recent.rows),1)

    def test_worker_does_not_transfer_exception_or_com_state(self):
        monitor=Monitor.__new__(Monitor)
        monitor.stop=Mock()
        monitor.stop.is_set.side_effect=[False,False,True]
        monitor.publish=Mock()
        notice=VolumeNotice(1,'zero')
        with patch('oasis92_levels.locate',return_value=(None,None)),patch('oasis92_levels.Window') as cls:
            cls.return_value.poll.side_effect=Protected(notice)
            monitor.collect(1)
        monitor.publish.assert_called_once_with(notice)
        monitor.stop.wait.assert_called_once_with(2.)
