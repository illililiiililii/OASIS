import json
from pathlib import Path
import unittest

from oasis_extent_correlation import correlate

ROOT = Path(__file__).resolve().parents[1] / 'docs/research/gd13my-hardware-acceleration/terra-fast-viewer'


def load(name):
    return json.loads((ROOT / name).read_text(encoding='utf8-sig'))


class ExtentCorrelation(unittest.TestCase):
    def test_recorded_extent_and_mmc(self):
        result = correlate(load('extent-mmc-1.probe.json'), load('block-mmc-1-file-match.json'),
                           load('block-mmc-1.probe.json'))
        self.assertEqual(result['candidate_head'], 322478)
        self.assertTrue(result['extent_last_matches_eoc'])
        self.assertTrue(result['fat_covers_range_once_in_order'])
        self.assertEqual((result['fat_single_sector_hits'], result['other_interleaved_requests']), (2181, 862))
        self.assertIn('not direct file-handle attribution', result['scope'])

    def test_truncated_trace_and_image_mismatch_are_rejected(self):
        candidate, prior = load('extent-mmc-1.probe.json'), load('block-mmc-1.probe.json')
        match = load('block-mmc-1-file-match.json')
        candidate['input']['app_sha256'] = 'wrong'
        with self.assertRaisesRegex(ValueError, 'identity'):
            correlate(candidate, match, prior)
        candidate['input']['app_sha256'] = prior['input']['app_sha256']
        next(e['data'] for e in candidate['events'] if e['event'] == 'mmc-read-trace')['dropped'] = 1
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            correlate(candidate, match, prior)
        next(e['data'] for e in candidate['events'] if e['event'] == 'mmc-read-trace')['dropped'] = 0
        next(e['data'] for e in candidate['events'] if e['event'] == 'fat-extent-trace')['unmatched'] = 1
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            correlate(candidate, match, prior)
