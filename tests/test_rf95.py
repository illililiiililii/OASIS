"""DMB RF loss versus tuner removal. No device I/O."""
from queue import SimpleQueue
from types import SimpleNamespace
import unittest

from gd13my_dmb_tuner import IncDmbTuner
from view_gd13my import WindowedRun


class Signal(unittest.TestCase):
    def setUp(self):
        self.a=IncDmbTuner(transport=b'\x47'+bytes(187))
        self.b=IncDmbTuner(primary=False)
        self.g=SimpleNamespace(controls=SimpleQueue(),messages=SimpleQueue(),
                               dmb_rf_only=True,dmb={0x40:self.a,0x41:self.b})

    def signal(self,on):
        self.g.controls.put(('dmb-input',on))
        self.assertTrue(WindowedRun.service_panel(self.g))
        self.assertFalse(WindowedRun.service_panel(self.g))

    def configure(self,t):
        for off,v in enumerate(t.RF_TEST_CHANNEL,t.RF_TUNING.start):
            t.write(2*off+1,v)
        t.write(2*0x53a+1,1)

    def test_receiver_without_signal_and_reacquisition(self):
        self.signal(False)
        for tuner in (self.a,self.b):
            self.assertTrue(tuner.present)
            self.assertFalse(tuner.signal)
            self.configure(tuner)
            tuner.service(200,1000)
            self.assertFalse(tuner.locked)
            self.assertEqual(tuner.read_word(0x510),0x0c00)
            self.assertEqual(tuner.read_word(0x709),0)
            self.assertIsNone(tuner.capture(188))
        self.signal(True)
        for tuner in (self.a,self.b):
            self.assertTrue(tuner.present and tuner.signal)
            self.assertFalse(tuner.locked)
            tuner.write(2*0x53a+1,1)
            tuner.service(299,1000)
            self.assertFalse(tuner.locked)
            tuner.service(300,1000)
            self.assertEqual(tuner.locked,tuner is self.a)
        first=self.a.capture(188)
        self.assertEqual(first,b'\x47'+bytes(187))
        self.assertTrue(self.a.streaming)
        self.signal(True)
        self.assertTrue(self.a.streaming)
        registers=dict(self.a.registers)
        self.signal(False)
        self.assertFalse(self.a.streaming or self.a.locked)
        self.assertEqual(self.a.registers,registers)
        self.assertIsNone(self.a.capture(188))
        self.signal(True)
        self.a.service(500,1000)
        self.assertFalse(self.a.locked)
        self.a.write(2*0x53a+1,1)
        self.a.service(600,1000)
        self.assertEqual(self.a.capture(188),first)

    def test_precision_viewer_still_disconnects_hardware(self):
        self.g.dmb_rf_only=False
        self.configure(self.a)
        self.signal(False)
        for tuner in (self.a,self.b):
            self.assertFalse(tuner.present)
            self.assertTrue(tuner.signal)
            self.assertFalse(tuner.registers)
        self.signal(True)
        self.assertFalse(self.a.locked)
        self.assertTrue(self.a.present and self.b.present)
