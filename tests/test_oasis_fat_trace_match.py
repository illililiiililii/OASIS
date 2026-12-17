import struct
import unittest
import json
from pathlib import Path

from oasis_fat_trace_match import inspect_chain


class FatTraceMatch(unittest.TestCase):
    def test_saved_evidence_preserves_correlation_scope(self):
        path = (Path(__file__).resolve().parents[1] /
                'docs/research/gd13my-hardware-acceleration/terra-fast-viewer/block-mmc-1-file-match.json')
        saved = json.loads(path.read_text(encoding='utf8-sig'))
        self.assertEqual(saved['clusters'], 279108)
        self.assertEqual(saved['nonconsecutive_transitions'], 0)
        self.assertTrue(saved['range_equals_observed'])
        self.assertEqual(saved['observed_filtered_run']['interleaved_other_requests'], 862)
        self.assertIn('not file-handle attribution', saved['scope'])

    def table(self, links):
        table = bytearray(64)
        for index, value in links.items():
            struct.pack_into('<I', table, 4 * index, value)
        return table

    def test_valid_contiguous_and_fragmented_chains(self):
        chain, eoc = inspect_chain(self.table({2: 3, 3: 4, 4: 0x0fffffff}), 2, 12, 4, 16)
        self.assertEqual((chain, eoc), ([2, 3, 4], 0x0fffffff))
        chain, _ = inspect_chain(self.table({2: 5, 5: 0x0ffffff8}), 2, 8, 4, 16)
        self.assertEqual(chain, [2, 5])

    def test_cycle_short_long_and_bad_eoc_rejected(self):
        for links, size in (({2: 3, 3: 2}, 12), ({2: 0x0fffffff}, 8),
                            ({2: 3, 3: 0x0fffffff}, 4), ({2: 0x0ffffff7}, 4),
                            ({2: 15, 15: 0x0fffffff}, 8)):
            with self.subTest(links=links, size=size), self.assertRaises(ValueError):
                inspect_chain(self.table(links), 2, size, 4, 15)
