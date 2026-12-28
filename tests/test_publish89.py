import unittest
from unittest.mock import Mock,patch,call
from oasis89_preview import publish


def conflict(code):
    e=PermissionError()
    e.winerror=code
    return e


class Publish(unittest.TestCase):
    @patch('time.sleep')
    def test_bounded_retry(self,wait):
        tmp=Mock()
        tmp.replace.side_effect=[conflict(32),conflict(5),conflict(33),None]
        self.assertEqual(publish(tmp,'lcd'),3)
        self.assertEqual(tmp.mock_calls,[call.replace('lcd')]*4)
        self.assertEqual(wait.mock_calls,[call(.001),call(.002),call(.004)])

    @patch('time.sleep')
    def test_no_stale_frame(self,wait):
        for fault,attempts in [(conflict(32),7),(conflict(87),1),(OSError(),1)]:
            tmp=Mock()
            tmp.replace.side_effect=fault
            with self.assertRaises(OSError):publish(tmp,'lcd')
            self.assertEqual(tmp.mock_calls,[call.replace('lcd')]*attempts)
        self.assertEqual(wait.call_count,6)
        self.assertEqual(publish(Mock(),'lcd'),0)
