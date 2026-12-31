from unittest import TestCase
from check_a011_controls import PANELS,TUNERS,TRIALS,R13,IDLE_R13
from check_a011_clock_return import elapsed


class StrictClock(TestCase):
    def test_alias_never_replaces_original(self):
        self.assertEqual(TRIALS[R13][1:],('2224','2225'))
        self.assertEqual(PANELS[IDLE_R13],R13)
        self.assertNotIn(IDLE_R13,TUNERS)

    def test_2226_does_not_replace_a_failed_whole_screen_comparison(self):
        from check_a011_handoff import reference
        control=reference('r12-2194-compare')
        observation=reference('r13-2226-compare')
        pixels=reference('r13-2226-pixels')
        trial=reference('r13-2226-clock')
        self.assertEqual(observation['motion'],trial['motion'])
        self.assertEqual(pixels['receipt'],trial['motion']['receipt'])
        self.assertEqual(observation['checks']['rgb'],control['checks']['rgb'])
        self.assertEqual((pixels['changed'],pixels['clock_differences']),(9,7))
        self.assertEqual((trial['trial'],trial['prior']),('2226','2224'))
        self.assertTrue(trial['prior_rejected'])
        self.assertIsNone(trial['motion']['whole_session_pass'])
        for evidence in (pixels,observation):
            self.assertFalse(evidence['exact_screen_pass'])
            self.assertFalse(evidence['physical'])

    def test_two_second_boundary_and_bad_utc(self):
        def record(ticks,guest,wall):
            return dict(tick_hz=32768,terminal_time_error=False,discovery=True,
                        samples=[[0]*4,[ticks,wall*1000000,wall,wall*32768-ticks*1000]],
                        elapsed_utc_ms=[[guest,wall]])
        normal=record(32768,1000,3000)
        self.assertEqual(elapsed(normal)['delta_ms'],2000)
        for data in (record(32735,999,3000),record(44335,1353,4000),
                     normal|dict(terminal_time_error=True),normal|dict(discovery=False),
                     normal|dict(elapsed_utc_ms=[[1000,2000]]),
                     normal|dict(samples=[[0]*4]),normal|dict(tick_hz=1000)):
            with self.assertRaises(ValueError):elapsed(data)
