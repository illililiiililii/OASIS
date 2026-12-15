"""OASIS USB listener boundaries and anonymized Samsung trial evidence."""
from pathlib import Path
import json
import unittest
from reconnect19 import reduce_logs

class Reconnect(unittest.TestCase):
    def test_epochs(self):
        ready = 'i30 USB attach ready.\n'
        opened = '23 usb_accessory_open 1 0\n'
        serial = ready + opened + '90 projection_exit 12 1\n' + ready + opened
        record = reduce_logs(serial, 'WinCE Android Auto 버전 요청 실패 native=5')
        self.assertEqual([x['opens_after_confirmed_exit'] for x in record['listeners']], [0, None])
        self.assertEqual(record['host'], ['other_write_error'])

    def test_pair(self):
        path = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration'
        b,c = (json.loads((path/f'reconnect19{case}.json').read_bytes()) for case in 'bc')
        self.assertEqual(b['listeners'][0]['opens_after_confirmed_exit'], 1)
        self.assertEqual(c['listeners'][0]['opens_after_confirmed_exit'], 0)
        self.assertEqual(len(c['listeners']), 3)
        first, retry, control = (row['events'] for row in c['listeners'])
        self.assertTrue(any(isinstance(x,list) and x[1:] == ['local_retired',1,0] for x in first))
        self.assertFalse(any(isinstance(x,str) for x in retry))
        for epoch in (first,control):
            self.assertLess(epoch.index('authenticated service discovery completed'),
                            epoch.index('FF10: DD accepted I420'))
        host = c['host']
        start = host.index('version_in') + 1
        end = host.index('detach',start)
        self.assertEqual(host[start:end], ['aoa','out_timeout_121'] * 3)
        self.assertLess(host.index('mtp',end), host.index('version_in',end))

if __name__ == '__main__':
    unittest.main()
