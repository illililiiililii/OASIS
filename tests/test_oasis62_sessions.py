"""Regression on redacted measurements, separate from executing a new phone trial."""
import json
import unittest
from pathlib import Path


class Measured62(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        doc = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis62'
        cls.trials = {r['trial']:r for r in json.loads((doc/'results.json').read_text())}

    def test_music_does_not_clear_video_stall(self):
        for trial, partial in [('linkB',0),('linkC',1)]:
            row=self.trials[trial]
            self.assertEqual(row['counts']['music_data'],row['counts']['lc_frames'])
            self.assertGreater(row['counts']['wave_nonzero'],0)
            self.assertEqual(row['probe']['video']['was_open'],partial)
            self.assertGreater(row['longest_video']['music'],0)
            self.assertGreater(row['longest_video']['ms'],80000)
            self.assertEqual(row['bulk']['write_failed'],0)

    def test_key_failure_is_not_a_pass(self):
        row=self.trials['linkD']
        self.assertEqual(row['route62'][-1]['counts'][:2],[2,1])
        self.assertIn('scanout',row['anomalies'])
        self.assertGreater(row['inventory61']['unknown'],0)
        self.assertEqual(row['transfer']['goodbyes'],0)

    def test_inactivity_boundary(self):
        row=self.trials['linkE']
        self.assertEqual(row['transfer']['rx_failure'],1)
        self.assertEqual(row['transfer']['goodbyes'],0)
        t=(row['last']['ticks']-row['streams'][0]['stop'])/32768
        self.assertAlmostEqual(t,20,delta=.05)

    def check_resume(self,row):
        self.assertEqual(row['auth'],1)
        self.assertEqual(row['starts'],['dsp','dsp'])
        self.assertGreater(min(row['shown']),0)
        self.assertEqual(row['route62'][-1]['counts'][:2],[1,1])
        self.assertFalse(row['anomalies'])
        self.assertEqual(row['inventory61']['unknown'],0)
        self.assertTrue(row['retirement']['balanced'])
        self.assertEqual(row['last']['received'],row['last']['acknowledged'])
        self.assertEqual(row['last']['pictures'],row['last']['retired'])
        self.assertEqual(row['last']['reason'],'authenticated local exit')
        for key in ('destroyed','listener','goodbyes','status_release'):
            self.assertEqual(row['transfer'][key],1)
        for stream in row['streams']:
            self.assertEqual(stream['sent'],1+stream['data'])
            self.assertEqual(stream['unmatched']+stream['failed'],0)

    def test_home(self):
        row=self.trials['linkF']
        self.check_resume(row)
        self.assertEqual(row['route62'][-1]['counts'][3:5],[2,2])

    def test_idle_return(self):
        row=self.trials['linkG']
        self.assertEqual(row['anomalies'],['scanout'])
        self.assertEqual(row['inventory61']['unknown'],1)
        self.assertEqual(row['last']['reason'],'authenticated local exit')
        self.assertEqual(row['auth'],1)
        idle=(row['streams'][1]['start']-row['streams'][0]['stop'])/32768
        self.assertGreater(idle,20)
        flow=row['transfer']
        self.assertGreater(flow['quiet_ping'],0)
        self.assertEqual(flow['quiet_echo'],flow['quiet_ping'])
        self.assertEqual(flow['rx_failure'],0)

    def test_home_after_idle(self):
        row=self.trials['linkH']
        self.check_resume(row)
        self.assertEqual(row['route62'][-1]['counts'][3:5],[2,2])
        elapsed=row['streams'][1]['start']-row['streams'][0]['stop']
        self.assertGreater(elapsed,20*32768)
        flow=row['transfer']
        self.assertGreater(flow['quiet_ping'],0)
        self.assertEqual(flow['quiet_echo'],flow['quiet_ping'])
        self.assertEqual(flow['rx_failure'],0)
        self.assertEqual(row['counts'].get('music_data',0),0)
