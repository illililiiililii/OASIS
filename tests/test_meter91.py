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

    def test_standby_requires_a_prior_claim(self):
        ready = LOG.replace(b'bt-pcm', b'bt-ready').replace(
            b'pictures91', b'video92 11.42 1 0 34 0 2.5 3.2\npictures91')
        marker = b'phone92 claimed\n'
        good = ready.replace(b'A2DP91 open', b'phone92 unavailable\n'+marker+b'A2DP91 open')
        self.assertEqual(active(good)['pc_video'],34)
        self.assertEqual(active(good.replace(b'bt-ready',b'bt-uyvy'))['pc_video'],34)
        self.assertEqual(active(good.replace(b'bt-ready',b'bt-status'))['pc_video'],34)
        self.assertEqual(active(good.replace(b'bt-ready',b'bt-guide'))['pc_video'],34)
        self.assertEqual(active(good.replace(b'bt-ready',b'bt-rows'))['pc_video'],34)
        for bad in (ready, ready+marker, good+marker, ready.replace(b'AA90 frame', marker+b'AA90 frame')):
            with self.assertRaises(ValueError):
                active(bad)
            with self.assertRaises(ValueError):
                active(bad.replace(b'bt-ready',b'bt-uyvy'))
            with self.assertRaises(ValueError):
                active(bad.replace(b'bt-ready',b'bt-rows'))
            with self.assertRaises(ValueError):
                active(bad.replace(b'bt-ready',b'bt-guide'))
            with self.assertRaises(ValueError):
                active(bad.replace(b'bt-ready',b'bt-status'))

    def test_manual_return_requires_terminal_and_new_owner_proof(self):
        base=LOG.replace(b'bt-pcm 10 0',b'bt-status 10 0\nphone92 claimed').replace(
            b'pictures91',b'video92 11.42 1 0 34 0 2.5 3.2\npictures91')
        end=b'AA90 release\nphone92 parked\n'
        claim=b'phone92 claimed\n'
        second=(b'AA90 attach\nAA90 external\nAA90 auth\nAA90 frame\nvideo92 21 2 1 36 0 3 5\n'
                b'pictures91 21 35 1\nlive90 21 1500 14 130 19 0.3 22 2 1.5 1 2 2 1 0 0 0 0 0\n')
        new=active(base+end+claim+second)
        self.assertEqual((new['auth'],new['released'],new['boundary']),(2,1,4))
        for bad in (base+end,base+end+claim,base+end+second,base+end+end+claim+second,
                    base+b'phone92 parked\n'+claim+second,base+end+b'A2DP91 closed\n'+claim+second,
                    base+end+claim+second.replace(b'AA90 auth\n',b''),
                    base+end+claim+second.replace(b'AA90 external\n',b'')):
            with self.assertRaises(ValueError):
                active(bad)

    def test_terminal_report_precedes_cleanup(self):
        for code in (b'guide-6', b'end-D', b'end-2'):
            for extra in (b'',b'AA90 resume\n',b'AA90 frame\n'):
                with self.subTest(code=code,extra=extra),self.assertRaises(ValueError):
                    active(LOG+b'AA90 '+code+b'\n'+extra)
        self.assertEqual(active(LOG+b'AA90 read-timeout\n'),active(LOG))

    def test_checked_rear_preparation_requires_exact_standby(self):
        prefix=b'rear94 115646 7.926\n'
        body=LOG.replace(b'bt-pcm 10 0',b'bt-status 342565 0\nphone92 claimed').replace(
            b'pictures91',b'video92 11.42 1 0 34 0 2.5 3.2\npictures91')
        good=prefix+body
        self.assertEqual(active(good),active(body))
        self.assertEqual(active(good.replace(b'\n',b'\r\n')),active(body))
        for bad in (body+prefix,prefix+good,prefix+LOG,good.replace(b'phone92 claimed\n',b''),
                    good.replace(b'115646',b'115645'),good.replace(b'7.926',b'0.0'),
                    good.replace(b'342565',b'342564'),good.replace(b'bt-status',b'bt-guide'),
                    good.replace(b'AA90 auth',b'absent'),good.replace(b'video92',b'absent')):
            with self.assertRaises(ValueError):
                active(bad)

    def test_quick_desktop_requires_matching_active_video(self):
        quick = LOG.replace(b'bt-pcm',b'bt-fast')
        with self.assertRaises(ValueError):
            active(quick)
        proof = b'video92 11.42 1 0 34 0 2.5 3.2\n'
        def with_proof(data):
            return active(quick.replace(b'pictures91',data+b'pictures91'))
        self.assertEqual(with_proof(proof)['pc_video'],34)
        for old,new in ((b'11.42',b'11.43'),(b'1 0 34',b'1 1 34'),(b'34 0',b'34 1')):
            with self.assertRaises(ValueError):
                with_proof(proof.replace(old,new))
