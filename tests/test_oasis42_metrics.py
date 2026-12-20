"""Synthetic timeline coverage. No phone or firmware required."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from oasis42_metrics import pcm_run, session


class Summary(unittest.TestCase):
    def test_reject_unverified_source(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / 'trace.log'
            p.write_text('unverified')
            with self.assertRaises(ValueError):
                session(p)

    def test_music_timing(self):
        rows = [f'rxmeta {n*32768} 4 0 8202 {2*n}.0 42' for n in range(151)]
        run = pcm_run(rows + ['rxmeta 10 3 0 23 1.0 0'] + rows[:30])
        self.assertEqual(run['packets'], 151)
        self.assertEqual(run['first_151'], dict(guest_s=150, wall_s=300))
        self.assertIsNone(pcm_run(rows[:-1])['first_151'])

    def test_cycle_boundary_and_final_sample(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / 'trace.log'
            p.write_text("""OEM A009 installed trio verified before and after RAM-only credentials and preferences
issued rear 2
trace 4 yielded to the stock display
rxmeta 5 4 0 8202
issued clear 6
issued rear 8
trace 9 yielded to the stock display
rxmeta 10 4 32770 2
issued clear 11
trace 32778 DirectDraw UYVY output presented
picture-ready 32779 2
focus-request 32782 4
issued radio 32783
counts {26092: 2}
guest_stopped {26092: 8}
last-stats {'live': 0}
final {'goodbye': True}
unrelated text must not be retained
""")
            data = session(p)
        one, two = data['cycles']
        self.assertEqual(one['late_8192'], 1)
        self.assertIsNone(one['yield_to_stop_s'])
        self.assertIsNone(one['picture'])
        self.assertEqual(two['clear_to_picture_s'], 1)
        self.assertEqual(two['present'], 32778)
        self.assertEqual(data['video_pushes'], 8)
        self.assertEqual(data['focus_requests'], [(32782, 4)])
        self.assertEqual(data['ticks']['radio'], [32783])
        self.assertEqual(data['final_resources']['live'], 0)
        self.assertNotIn('unrelated', str(data))
