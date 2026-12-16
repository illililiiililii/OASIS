"""OASIS private ARM/phone bench evidence, never counts emulated LCD or automatic reattach."""
import json
from pathlib import Path
from statistics import median
import unittest

DATA = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis29/handset.json'


def latencies(row):
    phase = 'start'
    result = []
    end = -1
    for ms, label in row['events']:
        if ms < end:
            raise ValueError('nonmonotonic')
        end = ms
        if label == 'present' and phase != 'hidden':
            if phase == 'pending':
                result.append(ms-released)
            phase = 'visible'
        elif label == 'hide' and phase == 'visible':
            phase = 'hidden'
        elif label == 'restore' and phase == 'hidden':
            released = ms
            phase = 'pending'
        else:
            raise ValueError('invalid transition')
    return result, phase


class TestPhone(unittest.TestCase):
    def test_logs(self):
        data = json.loads(DATA.read_bytes())
        baseline, = data['cycles']
        trial, observation = data['return29']
        self.assertEqual(latencies(baseline), ([339,280,285,917,852], 'pending'))
        times, phase = latencies(trial)
        self.assertEqual(phase, 'visible')
        self.assertEqual((len(times), min(times), median(times), max(times)), (10,188,653.5,923))
        self.assertEqual((trial['hidden'],trial['visible'],trial['presented']), (10,10,20))
        self.assertTrue(trial['retired'] and trial['authenticated'] and not trial['error'])
        self.assertEqual(trial['control'][1:3], [[3702,'OASIS16 STOP projected'],[3722,'OASIS16 START empty']])
        self.assertIn([3731,'resume'], trial['markers'])
        self.assertGreaterEqual(observation['seconds'],45)
        self.assertEqual([m for _,m in observation['post_close']],['aoa'])
        retry, = data['resume']
        self.assertEqual(retry['error'],['out','Timeout',121])
        self.assertFalse(retry['authenticated'])

    def test_invalid(self):
        for seq in ('present hide present', 'present hide restore hide', 'restore present'):
            with self.assertRaises(ValueError):
                latencies({'events':list(enumerate(seq.split()))})
