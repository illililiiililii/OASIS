"""Completion evidence is scoped to the current private transfer, not an IRQ fence."""
import unittest
from oasis36_ownership import Ownership, ICR, IPR


class Evidence(unittest.TestCase):
    def setUp(self):
        self.audit = Ownership()

    def issue(self, ch=0, pending=0):
        self.audit.descriptor(ch, 0x8010020c | ch << 12, 0xf0, 0, 128, 4, 1, 4, 4, 0)
        self.audit.transfer(ch, pending, 4)
        return self.audit.last[ch]

    def test_no_pending_clear(self):
        row = self.issue()
        self.audit.access(ICR, 1, 0, 1)
        self.assertNotIn('clear', row)

    def test_cleared_epoch(self):
        row = self.issue()
        self.audit.access(ICR, 1, 1, 1)
        self.assertIn('clear', row)
        self.audit.access(IPR, None, 1, 2)
        self.assertNotIn('read_set', row)

    def test_coalesced(self):
        self.issue()
        row = self.issue(pending=1)
        self.assertEqual(self.audit.access(IPR, None, 1, 2), 1)
        self.assertNotIn('read_set', row)
        self.assertEqual(self.audit.channels[0]['already_pending'], 1)
        self.audit.access(ICR, 1, 1, 3)
        fresh = self.issue()
        self.audit.access(IPR, None, 1, 4)
        self.assertGreater(fresh['read_set'], fresh['serial'])

    def test_two_channels(self):
        a = self.issue()
        b = self.issue(1, 1)
        self.audit.access(IPR, None, 3, 4)
        self.audit.access(ICR, 1, 3, 5)
        self.assertGreater(a['clear'], a['read_set'])
        self.assertNotIn('clear', b)
        self.assertGreater(b['read_set'], b['serial'])
        self.audit.start(0x803)
        late = self.issue(1, 2)
        self.audit.access(IPR, None, 2, 6)
        self.assertNotIn('read_set', late)
