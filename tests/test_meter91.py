import unittest

from oasis91_meter import active


LOG = (b'seed ready bt-pcm 10 0\nA2DP91 open\nAA90 attach\nAA90 external\nAA90 auth\n'
       b'AA90 frame\npictures91 11.42 33 0\nlive90 11.42 1000 12 100 17 0.2 16 1 1.2 1 1 1 0 0 0 0 0 0\n')


class Boundaries(unittest.TestCase):
    def test_valid_and_partial(self):
        expected = dict(boundary=1,t=11.42,touch=12,lcd=17,auth=1,released=0,pictures=33,closed=0)
        self.assertEqual(active(LOG),expected)
        early = b'A2DP91 closed\r\nA2DP91 open\r\n' + LOG.replace(b'A2DP91 open\n',b'')
        self.assertEqual(active(early),dict(expected,boundary=2))
        for stale in (LOG+LOG, LOG+b'A2DP91 closed\nA2DP91 open\n'):
            with self.assertRaises(ValueError):
                active(stale)
        self.assertEqual(active(LOG + b'pictures91 16.'),expected)

    def test_invalid(self):
        for suffix in (b'AA90 auth', b'A2DP91 closed', b'AA90 cleanup', b'AA90 release', b'AA90 attach', b'AA90 yield',
                       b'AA90 goodbye', b'AA90 receive', b'AA90 version-failed', b'user power off', b'AA90 output', b'AA90 usb'):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                active(LOG + suffix + b'\n')
        for key in (b'bt-pcm',b'external',b'AA90 auth',b'AA90 frame',b'pictures91',b'open',b'live90'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                active(LOG.replace(key,b'absent'))
