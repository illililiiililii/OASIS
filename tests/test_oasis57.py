"""PC-only evidence regressions, no Samsung or emulator startup."""
from types import SimpleNamespace
from unittest import TestCase, main
from unittest.mock import patch, Mock

from oasis57_guest import BLACK, Interruptions, stock_fm57
from oasis57_review import review, video_balance


class Evidence(TestCase):
    def test_fm_body_is_exact(self):
        from pathlib import Path
        from PIL import Image
        ref = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis57/fm57.png'
        with Image.open(ref) as frame:
            data = bytearray(frame.convert('RGB').tobytes())
        self.assertTrue(stock_fm57(data))
        data[123] ^= 1
        self.assertTrue(stock_fm57(data))
        data[-1] ^= 1
        self.assertFalse(stock_fm57(data))
        self.assertFalse(stock_fm57(None))

    def test_fresh_start_requires_idle_returned_surface(self):
        marker = b'i30 CE H.264 video stream started.'
        def observe(phase,returned,offset):
            sim=SimpleNamespace(uart=SimpleNamespace(output=marker), last_start57=offset,
                phase57=phase, observed=3, stream_base=0,
                options=SimpleNamespace(surface=SimpleNamespace(
                    active=False,pending=None,published=None,retired=returned),pictures=[{}]*3),
                record=Mock(),stop_trial=Mock(),transition57=lambda:True)
            Interruptions.sample(sim)
            return sim
        new = observe('back',3,-1)
        self.assertEqual(new.stream_base,3)
        new.stop_trial.assert_not_called()
        for bad in [observe('rear',3,-1),observe('back',2,-1),observe('return',3,0)]:
            bad.stop_trial.assert_called_once()
            self.assertEqual(bad.stream_base,0)

    def test_credit_window(self):
        events = [[t,t,k,3,c] for t,(k,c) in enumerate([
            (1,32769),(1,1),(2,32772),(1,0),(1,32770),(1,32769),(1,1),(2,32772)])]
        events.append([9,9,7,1,3])
        streams, taps = video_balance(events)
        self.assertEqual([s['unmatched'] for s in streams],[1,0])
        self.assertEqual(taps,{8:0})

    def test_blank_does_not_become_aa(self):
        pic = dict(seq=2, submit=3, reply=4, irq_ack=5, released=6,
                   fenced=True, status=0, missing=0, outside=False, size=30, consumed=30)
        lcd = dict(visible=False,lcd_rgb=BLACK,overlays=1,vid=2,plane_sha256='old')
        def trial(**changes):
            machine = SimpleNamespace(phase57='rear', authenticated=True,
                options=SimpleNamespace(pictures=[{}, dict(pic, **changes)]),
                acks=1, observed=1, stream_base=0, verified=1, previous_ack_tick=2, prior_plane57='old',
                clock_ticks=lambda:7, camera57=set(),first_cam57=20,rear_camera=SimpleNamespace(frames=21),
                record=Mock())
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
            del lcd['vid']
            with patch('oasis_aa_safety.SafetyMixin.safety_number',return_value=None):
                self.assertFalse(trial())
            with patch('oasis_aa_safety.SafetyMixin.safety_number',return_value=21):
                self.assertTrue(trial())
                self.assertFalse(trial(fenced=False))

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
