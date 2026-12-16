"""Register audit invariants without starting either interpreter."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from oasis_qdma24 import Audit, IPR, ICR, CACHE


class Completion(unittest.TestCase):
    def test_default_is_transparent(self):
        a = Audit()
        for mask in range(256):
            self.assertEqual(a.access(IPR, None, mask, 1), mask)
            self.assertIsNone(a.access(ICR, mask, mask, 2))
        for addr in CACHE:
            for value in (0, 1, None):
                self.assertIsNone(a.access(addr,value,0,3))

    def test_delayed_bits_only_after_transfer(self):
        a = Audit(2)
        for mask in range(16):
            a = Audit(2)
            for i in range(4):
                if mask & (1 << i):
                    a.transfer(i,0,128)
            self.assertEqual(a.access(IPR,None,0,1),0)
            reads = [a.access(IPR,None,0x8f,1) for _ in range(3)]
            self.assertEqual(reads,[0x8f ^ mask,0x8f ^ mask,0x8f])

    def test_overlap_and_early_clear_visible(self):
        a = Audit(3)
        a.start(0x803)
        a.transfer(1,0,1024)
        a.transfer(1,2,64)
        a.transfer(2,2,32)
        a.access(ICR,2,6,1)
        a.seal(4,2)
        a.start(0x804)
        log, = a.logs
        self.assertEqual(log['pending'],4)
        self.assertEqual(log['outstanding_delay'],[0,0,3,0])
        self.assertEqual(log['channels'][1],dict(transfers=2,bytes=1088,
                         already_pending=1,cleared=1,cleared_before_visible=1))
        self.assertEqual(a.access(IPR,None,4,2),0)
        self.assertEqual(log['outstanding_delay'][2],3)

    def test_bound(self):
        for n in (-1,17):
            with self.assertRaises(ValueError):
                Audit(n)


if __name__ == '__main__':
    unittest.main()
