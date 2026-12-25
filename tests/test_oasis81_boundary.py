import unittest
from types import SimpleNamespace as N
from oasis58_live import Fusion


class TestBoundary(unittest.TestCase):
    def test_samples_are_not_an_ownership_override(self):
        trial=N(uart=N(output=b''), args=N(stage64='late71',after_music=False,interruptions=False),
                starts=0,observed=0,acks=0,phase57='fm',frames58=0,options=N(pictures=[]),
                record=lambda *a,**kw:None)
        for msg,delta,lost in [(b'O61 DSP no target',1,0),(b'O61 lost target',0,1),
                               (b'O61 DSP no target'*2,2,1)]:
            trial.uart.output+=msg
            Fusion.sample(trial)
            self.assertEqual(trial.notarget61,delta==1)
            self.assertEqual(trial.boundary81['delta'],delta)
            self.assertEqual(trial.boundary81['lost'],lost)
        trial.phase57='aa'
        Fusion.sample(trial)
        self.assertIsNone(trial.boundary81)
