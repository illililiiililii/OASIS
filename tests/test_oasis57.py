"""PC-only evidence regressions, no Samsung or emulator startup."""
from types import SimpleNamespace
from unittest import TestCase, main
from unittest.mock import patch, Mock

from oasis57_guest import BLACK, Interruptions
from oasis57_review import review


class Evidence(TestCase):
    def test_blank_does_not_become_aa(self):
        pic = dict(seq=2, submit=3, reply=4, irq_ack=5, released=6,
                   fenced=True, status=0, missing=0, outside=False, size=30, consumed=30)
        lcd = dict(visible=False,lcd_rgb=BLACK,overlays=1,vid=2,plane_sha256='old')
        def trial(**changes):
            machine = SimpleNamespace(phase57='rear', authenticated=True,
                options=SimpleNamespace(pictures=[{}, dict(pic, **changes)]),
                acks=1, observed=1, verified=1, previous_ack_tick=2, prior_plane57='old',
                clock_ticks=lambda:7, record=Mock())
            ok = Interruptions.transition57(machine)
            self.assertEqual(machine.verified,1)
            self.assertEqual(machine.observed,1+ok)
            self.assertEqual(machine.acks,1+ok)
            return ok
        with patch('oasis57_guest.screen',return_value=lcd):
            self.assertTrue(trial())
            for key,value in [('fenced',False),('irq_ack',7),('consumed',0),
                              ('seq',3),('outside',True),('missing',4),('released',0)]:
                self.assertFalse(trial(**{key:value}),key)
            lcd['plane_sha256']='unexpected'
            self.assertFalse(trial())
            lcd.update(plane_sha256='old',lcd_rgb='camera-or-AA')
            self.assertFalse(trial())

    def test_do_not_credit_camera_with_touch_response(self):
        events = [[0,10,7,1,3,0,50,20,8,19], [40,14,2,4,0,0,50,24,8,23],
                  [60,20,1,3,0,100,51,24,9,23]]
        stats = dict(bound=True,headers=({},False),counts={})
        rows = ['AAP counters '+repr(stats),'timeline50 '+repr(events)]
        self.assertEqual(review(rows)['taps'][0]['until'],'data')
        gap = review(rows+['rear 1 15'])['taps'][0]
        self.assertEqual((gap['until'],gap['host_video'],gap['host_music']),
                         ('interruption',0,4))
        self.assertFalse(review(rows)['finished'])
        stats['headers']=({},True)
        with self.assertRaises(ValueError):
            review(rows+['AAP counters '+repr(stats)])


if __name__ == '__main__':
    main()
