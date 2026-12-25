import unittest
from oasis80_iva import Observer, MAIL, ICR, IPR


class Census(unittest.TestCase):
    def test_queue_is_not_inferred_from_defaults(self):
        a = Observer()
        a.observe(0x01c0483c, 4, 1, 5)
        a.observe(0x01c00260, 4, 0x10, 6)
        a.observe(0x01c0483c, 4, 1, 7)
        a.observe(0x01c0481c, 4, 1, 8)
        self.assertEqual(a.result()['triggers'], {'ch1/qunknown': 1, 'ch1/q1': 1, 'ch0/q0': 1})

    def test_other_read_does_not_fence_mailbox(self):
        a = Observer()
        a.observe(MAIL, 4, 1, 1)
        for addr in (ICR, IPR, MAIL - 8, MAIL + 4):
            a.observe(addr, 4, None, 2)
        a.observe(MAIL, 2, None, 3)
        self.assertTrue(a.result()['unread_clear'])
        a.observe(MAIL, 4, 1, 4)
        a.observe(MAIL, 4, None, 5)
        self.assertFalse(a.result()['unread_clear'])
        self.assertEqual(a.operations['reclear_without_read'], 1)
        self.assertEqual(a.operations['read_after_mail_clear'], 1)
