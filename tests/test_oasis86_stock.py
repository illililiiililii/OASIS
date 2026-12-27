import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace

from oasis86_stock import Panel, fm_powerup


class Stock(unittest.TestCase):
    def test_fm_memory_keeps_other_messages(self):
        radio=SimpleNamespace(band=0x81)
        seen=[]
        micom=SimpleNamespace(radio=radio,reply=seen.append)
        fm_powerup(micom)
        zero=b'\xe0\x05\x14\0\0\0\0'
        controls=[b'\xe0\x02\x1a\x03',b'\xe0\x02\x14\x81',zero[:-1]+b'\x01']
        with patch('builtins.print'):
            for b in controls+[zero]:
                micom.reply(b)
            self.assertEqual(seen,controls+[b'\xe0\x05\x14\x81\0\0\0'])
            micom.radio.band=0x71
            with self.assertRaises(ValueError):
                micom.reply(zero)
        self.assertEqual(len(seen),4)

    def test_locked_input_not_sent_twice(self):
        g=SimpleNamespace(blocked_since=None)
        f=Mock()
        f.read_text.side_effect=[PermissionError(), 'tap 12 23', 'tap 12 23']
        f.unlink.side_effect=[PermissionError(),None]
        with patch('oasis86_stock.monotonic',side_effect=[1,1.5]):
            self.assertIsNone(Panel.consume(g,f))
            self.assertIsNone(Panel.consume(g,f))
            self.assertEqual(Panel.consume(g,f),['tap','12','23'])
        self.assertIsNone(g.blocked_since)
        self.assertEqual(f.unlink.call_count,2)

    def test_permanent_lock_aborts(self):
        g=SimpleNamespace(blocked_since=None)
        f=Mock()
        f.read_text.side_effect=PermissionError()
        with patch('oasis86_stock.monotonic',side_effect=[1,3.01]):
            self.assertIsNone(Panel.consume(g,f))
            with self.assertRaises(PermissionError):
                Panel.consume(g,f)
        f.unlink.assert_not_called()


if __name__=='__main__':
    unittest.main()
