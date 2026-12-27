import json
import unittest
from pathlib import Path
from check86_return import measure


class StockReturn(unittest.TestCase):
    def setUp(self):
        self.raw=(Path(__file__).resolve().parents[1]/
                  'docs/research/gd13my-hardware-acceleration/oasis86/sync86.jsonl').read_bytes()

    def test_real_stock_trace_detects_partial_despite_two_correct_numbers(self):
        s=measure(self.raw)
        self.assertEqual(s['layers'],dict(masked=12,number_without_full_foreground=2,visible=2))
        self.assertEqual([i['keys'] for i in s['changes']],[0,307977,308873,360777])
        for k in ('first8','observed','full'):
            self.assertEqual(s[k],'FAIL incomplete stock camera foreground')

    def test_release_and_session_proof(self):
        events=[json.loads(r) for r in self.raw.splitlines()]
        def pack():
            return b'\n'.join(json.dumps(r).encode() for r in events)
        events[-1]['isp']['irq']-=1
        self.assertEqual(measure(pack())['full'],'FAIL release not shown')
        events[-1]['returned']=False
        with self.assertRaises(ValueError):
            measure(pack())
        with self.assertRaises(ValueError):
            measure(b'\n'.join(self.raw.splitlines()[:-1]))


if __name__=='__main__':
    unittest.main()
