import unittest
from unittest.mock import patch

from oasis92_spacing import Spacing
from test_route90 import Status, Synthetic, EVENTS


class Timing(unittest.TestCase):
    def test_idle_gap_and_reset(self):
        log=Spacing()
        self.assertIsNone(log.sample(0))
        log.begin(3)
        log.picture.observed(3.25)
        log.lcd.observed(4)
        log.begin(5)
        self.assertEqual(log.sample(102),(1,0,99000,1,250,98750,1,1000,98000))
        log.picture.observed(103)
        self.assertEqual(log.sample(104,True),(1,1,101000,2,99750,1000,1,1000,100000))
        self.assertIsNone(log.sample(105))
        log.begin(300)
        self.assertEqual(log.sample(300.5),(2,0,500,0,0,500,0,0,500))

    @patch('oasis90_fast.metric')
    def test_manual_session(self,metric):
        guest=Status()
        def event(label):
            snippet=next(w for w,name in EVENTS.items() if name==label)
            for byte in snippet+b'\r\n':
                guest.uart.output.append(byte)
                guest.service_usb_test()
        event('frame')
        event('sw-picture')
        guest.last_frame=None
        frames=iter((b'one',b'one',b'two'))
        def publish(view):
            frame=next(frames)
            if frame!=view.last_frame:
                view.last_frame=frame
            return 17
        with patch.object(Synthetic,'publish_frame',publish,create=True):
            for _ in range(3):
                self.assertEqual(guest.publish_frame(),17)
        event('yield')
        event('sw-picture')
        event('resume')
        event('release')
        event('cleanup')
        logs=[call.args for call in metric.call_args_list if call.args[0]=='spacing92']
        self.assertEqual([(v[2],v[3],v[5],v[8]) for v in logs],[(1,1,1,2),(2,1,0,0)])
        self.assertEqual(guest.counts90['sw-picture'],2)
        self.assertIsNone(guest.spacing92.started)

    def test_independent_instances(self):
        left,right=Spacing(),Spacing()
        left.begin(2)
        right.begin(10)
        left.picture.observed(4)
        self.assertEqual(right.sample(10),(1,0,0,0,0,0,0,0,0))
