from hashlib import sha256
import unittest

from check86_layers import explain_plane, STOCK_PRIMARY, STOCK_KEY_PIXELS, KEY, LENGTH
from oasis79_order import capture_timing


class Front(unittest.TestCase):
    def test_reject_wrong_count_or_wrong_key_position(self):
        data=KEY*92000+bytes(2*(LENGTH-92000))
        digest=sha256(data).hexdigest()
        self.assertEqual(explain_plane(digest,92000),('fill',92000))
        for d,k in [(digest,92001),(sha256(data[-2:]+data[:-2]).hexdigest(),92000),
                    (STOCK_PRIMARY,STOCK_KEY_PIXELS-1),(STOCK_PRIMARY,float(STOCK_KEY_PIXELS)),
                    (digest,-1),(digest,LENGTH+1)]:
            with self.assertRaises(ValueError):
                explain_plane(d,k)

    def test_camera_only_is_not_the_warning(self):
        self.assertEqual(explain_plane(sha256(KEY*LENGTH).hexdigest(),LENGTH),('fill',LENGTH))
        self.assertEqual(explain_plane(STOCK_PRIMARY,STOCK_KEY_PIXELS),('warning',LENGTH))
        with self.assertRaises(ValueError):
            explain_plane(sha256(KEY*(LENGTH-1)+b'\0\x01').hexdigest(),LENGTH-1)

    def test_no_timing_from_incomplete_trace(self):
        with self.assertRaises(ValueError):
            capture_timing([],[])
        with self.assertRaises(ValueError):
            capture_timing([],[dict(event='capture74')]+[{}]*16+[dict(event='clear')])
