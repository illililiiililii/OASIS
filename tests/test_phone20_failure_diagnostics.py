"""Exercise the isolated PC phone adapter without a phone or USB access."""
import unittest
from unittest.mock import Mock

from i30_receiver.transport import Timeout
from phone20 import Direct


class PhoneFailureDiagnostics(unittest.TestCase):
    def test_out_timeout_records_size_and_error_without_payload(self):
        device = Direct.__new__(Direct)
        device.cpu = Mock()
        device.cpu.mem_read.return_value = b'private-data'
        device.link = Mock()
        device.link.write.side_effect = Timeout('timeout', native_error=121)
        device.last_failure = None
        result = device.bulk(1, 0, 0, 0, 12, 0x1000, 0)
        self.assertEqual(result, 0)
        self.assertEqual(device.error, ('out', 'Timeout', 121))
        self.assertEqual(device.last_failure['requested'], 12)
        self.assertEqual(device.last_failure['timeout_ms'], 1500)
        self.assertEqual(device.last_failure['native_error'], 121)
        self.assertGreaterEqual(device.last_failure['wall_ms'], 0)
        self.assertNotIn('private-data', repr(device.last_failure))


if __name__ == '__main__':
    unittest.main()
