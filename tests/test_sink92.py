"""No real mixer writes or phone access."""
from io import BytesIO
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from oasis90_fast import refresh_bt91
from oasis92_sink import recover, select, RestoreError, await_permission, stream_still_active


class Sink(unittest.TestCase):
    def setUp(self):
        self.gain = Mock()
        self.gain.GetMute.return_value = False
        self.gain.GetMasterVolume.return_value = .2
        self.session = SimpleNamespace(ProcessId=7, State=1, DisplayName='장치(Phone A2DP SNK)',
                                       InstanceIdentifier='this', SimpleAudioVolume=self.gain)
        self.lookup = Mock(return_value=self.session)
        self.meter = Mock()
        self.meter.GetPeakValue.side_effect = [2e-10]*41 + [0.1]*2 + [0.]*48

    def run_repair(self, sleep=lambda s: None):
        return recover(self.lookup, lambda s: self.meter, sleep)

    def test_output_identity_rechecked_on_each_side_of_enumeration(self):
        from unittest.mock import patch
        from oasis92_sink import matched_output
        def device(key='default',level=.6,muted=False):
            gain=Mock()
            gain.GetMute.return_value=muted
            gain.GetMasterVolumeLevelScalar.return_value=level
            return SimpleNamespace(id=key,EndpointVolume=gain)
        for problem in (device('changed'),device(level=0),device(level=2),
                        device(muted=True),device(level=float('nan'))):
            for before in (True,False):
                first,last=(problem,device()) if before else (device(),problem)
                with patch('oasis92_sink.default_output',side_effect=[first,last]), \
                     patch('oasis92_sink.output_sessions',return_value=[self.session]) as enumerate_once:
                    self.assertIsNone(matched_output('default',7,'Phone',lambda:7))
                    if before:
                        enumerate_once.assert_not_called()
                    else:
                        enumerate_once.assert_called_once_with(first,7)
        for pids in ([8,7],[7,8],[7,7]):
            first=device()
            with patch('oasis92_sink.default_output',side_effect=[first,device()]), \
                 patch('oasis92_sink.output_sessions',return_value=[self.session]) as once:
                result=matched_output('default',7,'Phone',Mock(side_effect=pids))
                self.assertIs(result,self.session if pids==[7,7] else None)
                if pids[0]==7:
                    once.assert_called_once_with(first,7)
        self.gain.SetMute.assert_not_called()

    def test_only_matching_active_service(self):
        other = SimpleNamespace(**vars(self.session))
        self.assertIs(select([self.session], 7, 'Phone'), self.session)
        self.assertIsNone(select([self.session], 8, 'Phone'))
        self.assertIsNone(select([self.session], 7, 'one'))
        self.assertIsNone(select([self.session, other], 7, 'Phone'))
        other.DisplayName = '장치(Other A2DP SNK)'
        self.assertIsNone(select([self.session, other], 7, 'Phone'))
        other.State = 0
        self.assertIs(select([self.session, other], 7, 'Phone'), self.session)
        self.assertIsNone(select([other], 7, 'Other'))

    def test_recovered_requires_post_pulse_signal(self):
        self.assertEqual(self.run_repair(), 'recovered')
        self.assertEqual([c.args for c in self.gain.SetMute.call_args_list], [(1, None), (0, None)])
        self.gain.SetMasterVolume.assert_not_called()
        self.meter.GetPeakValue.side_effect = [0.]*90+[.7]
        self.assertEqual(self.run_repair(), 'quiet')

    def test_audible_at_end_of_window_is_not_pulsed(self):
        self.meter.GetPeakValue.side_effect = [0.]*39+[.2]
        self.assertEqual(self.run_repair(), 'signal')
        self.gain.SetMute.assert_not_called()

    def test_no_pulse_if_stream_stops_or_output_recovers(self):
        self.assertEqual(recover(self.lookup,lambda s:self.meter,lambda _:None,allow=lambda:False),'cancelled')
        self.meter.GetPeakValue.side_effect = [0.]*40+[.4]
        self.assertEqual(recover(self.lookup,lambda s:self.meter,lambda _:None,allow=lambda:True),'signal')
        self.gain.SetMute.assert_not_called()

    def test_no_signal_or_bad_peak_while_radio_confirmation_pending(self):
        for value,expected in [(0.,True),(.4,False)]:
            self.meter.GetPeakValue.side_effect = [0.,value,0.]
            ready = Mock(side_effect=[False,False,False,True])
            self.assertIs(await_permission(self.meter,ready),expected)
            self.assertTrue(all(c.args==(.05,) for c in ready.call_args_list))
        self.meter.GetPeakValue.side_effect = [float('nan')]
        with self.assertRaises(ValueError):
            await_permission(self.meter,lambda _:False)

    def test_private_confirmation_rejects_eof_or_partial_command(self):
        from unittest.mock import patch
        for msg in (b'',b'P',b'PP\n',b'N\n',b'P\n',b'P\r\n'):
            with patch('sys.stdin',SimpleNamespace(buffer=BytesIO(msg))), patch('builtins.print'):
                self.assertIs(stream_still_active(self.meter), msg in (b'P\n',b'P\r\n'))

    def test_existing_mute_zero_and_new_mute_all_protected(self):
        self.gain.GetMute.return_value = True
        self.assertEqual(self.run_repair(), 'protected')
        self.gain.GetMute.return_value = False
        self.gain.GetMasterVolume.return_value = 0
        self.assertEqual(self.run_repair(), 'protected')
        self.gain.GetMasterVolume.return_value = .1
        self.gain.GetMute.side_effect = [False, True]
        self.assertEqual(self.run_repair(), 'protected')
        self.gain.SetMute.assert_not_called()

    def test_never_transfer_to_replacement(self):
        self.lookup.side_effect = [None, self.session, SimpleNamespace(InstanceIdentifier='new')]
        self.assertEqual(self.run_repair(), 'unmatched')
        self.assertEqual(self.run_repair(), 'changed')
        self.gain.SetMute.assert_not_called()

    def test_missing_meter_is_not_silence(self):
        self.meter.GetPeakValue.side_effect = [float('nan')]
        with self.assertRaises(ValueError):
            self.run_repair()
        self.gain.SetMute.assert_not_called()

    def test_invalid_final_meter_and_gain_are_protected(self):
        self.meter.GetPeakValue.side_effect = [0.]*40 + [float('nan')]
        with self.assertRaises(ValueError):
            self.run_repair()
        self.gain.GetMasterVolume.return_value = float('nan')
        self.assertEqual(self.run_repair(), 'protected')
        self.gain.SetMute.assert_not_called()

    def test_interrupted_and_transient_restore_error(self):
        def interrupt(s):
            if s == .25:
                raise InterruptedError
        self.gain.SetMute.side_effect = [None, OSError(), None]
        with self.assertRaises(InterruptedError):
            self.run_repair(interrupt)
        self.assertEqual([c.args[0] for c in self.gain.SetMute.call_args_list], [1, 0, 0])

    def test_restore_failure_reported(self):
        self.gain.SetMute.side_effect = [None] + [OSError()]*4
        with self.assertRaises(RestoreError):
            self.run_repair()

    def test_repair_does_not_send_a_reconnect(self):
        child = SimpleNamespace(stdin=BytesIO(), poll=lambda: None)
        self.assertTrue(refresh_bt91(child, sound=True))
        self.assertEqual(child.stdin.getvalue(), b'S')

    def test_check_does_not_report_signal_after_device_change(self):
        self.lookup.side_effect = [self.session,None]
        self.meter.GetPeakValue.side_effect = [.1]*40
        self.assertEqual(self.run_repair(), 'changed')
        self.gain.SetMute.assert_not_called()

    def test_post_recovery_mute_is_preserved(self):
        self.gain.GetMute.side_effect = [False,False,False,True]
        self.assertEqual(self.run_repair(), 'protected')
        self.assertEqual([c.args for c in self.gain.SetMute.call_args_list], [(1,None),(0,None)])

    def test_missing_session_identity_does_not_indicate_mute(self):
        self.session.InstanceIdentifier = ''
        self.assertEqual(self.run_repair(), 'unmatched')
        self.gain.SetMute.assert_not_called()
        self.meter.GetPeakValue.assert_not_called()
