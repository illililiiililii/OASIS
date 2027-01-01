"""Recorded outcomes must belong to the same R14 PC run and retain its failures."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from check_a011_r14_hold import DOC, review


class Hold(unittest.TestCase):
    def run_review(self):
        with patch('sys.argv', ['check_a011_r14_hold']):
            return review()

    def test_pinned_record(self):
        saved = DOC/'oasis91'/'a011-r14-hold.json'
        result = self.run_review()
        self.assertEqual(json.loads(saved.read_bytes()), result)
        self.assertFalse(result['release'])
        self.assertEqual(result['terminal_poll'], [False, True, True, True])

    def test_mixed_or_misleading_evidence(self):
        original = Path.read_bytes
        cases = (
            ('c2-restore', ('origin',), 'stale'),
            ('c2-restore', ('rows',5,'terminal_poll','writes'), 3317),
            ('c1-user', ('history','restore-cold','map_overlay'), 1),
            ('repeat-undo-camera', ('observation','full','guide'), 15217),
            ('repeat-undo-camera', ('observation','first8'), 'pass'),
            ('reinstall26', ('partial',), [[1,'dma']]),
            ('repeat-rear-set', ('cases',2,'suffix_model','observed'), 0),
            ('aa2233', ('phone',), True),
            ('aa2233', ('route','camera','8','ok'), False),
            ('tuner2238', ('report','video_ack'), 41),
            ('phone-preflight', ('desktop_compatible',), True),
        )
        for name, keys, value in cases:
            def altered(path):
                raw = original(path)
                if path.name != 'a011-r14-' + name + '.json':
                    return raw
                data = item = json.loads(raw)
                for key in keys[:-1]:
                    item = item[key]
                item[keys[-1]] = value
                return json.dumps(data).encode()
            with self.subTest(name=name, keys=keys), patch.object(Path, 'read_bytes', altered):
                with self.assertRaises(AssertionError):
                    self.run_review()
