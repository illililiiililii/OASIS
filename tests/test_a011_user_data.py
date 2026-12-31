from hashlib import sha256
from io import BytesIO
from unittest import TestCase
import check_a011_user_data as data


class UserData(TestCase):
    def setUp(self):
        self.before={data.LOG:b'a','/navi/bkuphcs':bytes.fromhex(data.PREF),
                     **{str(i):b'unchanged' for i in range(16)}}

    def test_log_only(self):
        self.assertEqual(data.compare(self.before,dict(self.before)),[])
        self.assertEqual(data.compare(self.before,self.before|{data.LOG:b'b'}),[data.LOG])

    def test_no_missing_added_replaced_or_changed_files(self):
        missing=dict(self.before)
        del missing[data.LOG]
        for invalid in (missing,missing|{'other':b'a'},self.before|{'extra':b''},
                        self.before|{'0':b'x'},self.before|{'/navi/bkuphcs':bytes(32)}):
            with self.assertRaises(ValueError):
                data.compare(self.before,invalid)

    def test_volume_boundaries(self):
        payload=bytes(1048577)
        f=BytesIO(payload+b'next')
        self.assertEqual(data.stream_hash(f,len(payload)),sha256(payload).hexdigest())
        self.assertEqual(f.read(),b'next')
        with self.assertRaises(ValueError):data.stream_hash(BytesIO(payload[:-1]),len(payload))
        with self.assertRaises(ValueError):data.settings(bytes(100))
