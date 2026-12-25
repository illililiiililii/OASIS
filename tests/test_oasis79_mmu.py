import unittest
from oasis79_mmu import trace


class FlushOrder(unittest.TestCase):
    def test_failure_does_not_attest_invalidation(self):
        for n in (768000,770048):
            good,lost=(trace(n,f) for f in (False,True))
            for step in ('setup','undo'):
                row=good[step]
                fault=lost[step]
                self.assertEqual((row['scratch'],fault['scratch']),(1,0))
                self.assertEqual(dict(row,scratch=0),fault)
                end=row['events']
                self.assertEqual(row['accesses'],[[end-1,'read','0x10258568',96,0],
                                                  [end,'write','0x10258574',96,1]])
                self.assertLess(max(row['last_table'],row['last_count'],row['ledger']),end-1)
            self.assertEqual(good['setup']['ok'],int(n==770048))
            self.assertEqual((good['undo']['ok'],good['undo']['entries']),(1,0))
            self.assertGreater(good['undo']['ledger'],good['undo']['last_table'])
            self.assertFalse(good['physical_release'] or lost['physical_release'])
