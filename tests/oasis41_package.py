"""PC-only negative controls for the exact A008 offline archive and driver."""
from hashlib import sha256
import unittest

from oasis40_cycle import offline_trust, SERVICE_PINS
from oasis40_package import app_files, load, SERVICE_DEST, DRIVER


class OfflineProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pair = load(SERVICE_DEST / 'USB/GD13MY')
        if tuple(sha256(x).hexdigest() for x in pair) != SERVICE_PINS:
            raise ValueError('Unexpected archive')
        cls.entries = list(app_files(*pair))
        cls.driver = dict((k.casefold(), v) for k, v in cls.entries)[DRIVER]

    def test_reviewed(self):
        result = offline_trust(self.entries)
        self.assertEqual(result['physical_installation'], 'HOLD')
        self.assertEqual(result['ca_expires'], '2044-06-05T18:28:19+00:00')
        self.assertEqual(result['ca_spki_sha256'],
                         '1fe3b1332b634aaeaa2eac59289a38dfd43475183b58bb88e6e48bab71f4ab56')

    def test_excludes_extra_material(self):
        for entry in [(DRIVER.upper(), b''), ('/i30-aare-peer-sha256.txt', b''),
                      ('/CA.DER', b''), ('/test.exe', b'I30UTC01'),
                      ('/extra.dat', b'-----BEGIN CERTIFICATE-----')]:
            with self.subTest(path=entry[0]), self.assertRaises(ValueError):
                offline_trust([(DRIVER, self.driver), entry])

    def test_wrong_dll(self):
        with self.assertRaisesRegex(ValueError, 'Unreviewed USB'):
            offline_trust([(DRIVER, self.driver[:-1])])


if __name__ == '__main__':
    unittest.main()
