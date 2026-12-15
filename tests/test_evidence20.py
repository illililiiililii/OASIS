"""Offline regression checks for OASIS session evidence. No device or DLL needed."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from evidence20 import REPORT, audit, counters, recovery_times, rows


class EvidenceTests(unittest.TestCase):
    def test_results_rebuild_from_logs(self):
        summary = json.loads((REPORT/'result20.json').read_text(encoding='utf-8'))
        summary.pop('guest19c')
        self.assertEqual(audit(), summary)

    def test_cannot_count_partial_or_hidden_frames(self):
        _, events, _ = rows('hide20.log')
        i = next(i for i, event in enumerate(events) if event[1] == 'hide')
        j = next(i for i, event in enumerate(events) if event[1] == 'restore')
        for bad in (events[:i], events[:j]+events[j+1:],
                    events[:i+1]+[[events[i][0], 'present']]+events[i+1:],
                    events[:j+1]+[[events[j][0], 'present']]+events[j+1:]):
            with self.assertRaises(AssertionError):
                recovery_times(bad, 10)

    def test_gap_is_a_pre_tls_failure(self):
        _, first, _, second = rows('gap20.jsonl')
        self.assertTrue(first['retired'] and first['presented']==4)
        self.assertEqual(first['endpoints'],second['endpoints'])
        self.assertEqual(second['error'], ['out','Timeout',121])
        self.assertEqual(second['stages'], [])
        self.assertEqual(second['transfers'], 0)

    def test_callbacks_are_not_full_sessions(self):
        result = counters(b'1 usb_accessory_open 0 0\n2 usb_accessory_end 0 0\n'
                          b'3 usb_accessory_open 1 0\n4 usb_accessory_end 0 0\n')
        self.assertEqual([s['callback_data'] for s in result['sessions']], [[0,0],[1,0]])
        self.assertFalse(any('sum' in row for row in result['sessions']))
