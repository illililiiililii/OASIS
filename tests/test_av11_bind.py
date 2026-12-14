"""Synthetic Windows sharing tests. No production or physical USB access."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import unittest

from av11_bind import bind


@unittest.skipUnless(os.name == 'nt', 'Windows sharing')
class Binding(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.data = self.root/'USB'/'APP.hdr'
        self.data.parent.mkdir()
        self.data.write_bytes(b'abc')
        self.meta = self.root/'manifest.json'
        self.meta.write_text(json.dumps({'files': {'app.hdr': {'bytes': 3}}}))
        self.pin = sha256(self.meta.read_bytes()).hexdigest()

    def test_protect_until_exit(self):
        with bind(self.root, self.pin):
            for p in (self.data, self.meta):
                self.assertTrue(p.read_bytes())
                with self.assertRaises(PermissionError):
                    p.open('r+b').close()
                with self.assertRaises(PermissionError):
                    p.rename(p.with_suffix('.moved'))
        self.data.write_bytes(b'xyz')

    def test_active_writer(self):
        with self.data.open('r+b'), self.assertRaises(PermissionError), bind(self.root, self.pin):
            self.fail('Accepted an active writer')
        self.meta.open('r+b').close()

    def test_reject_manifest(self):
        with self.assertRaisesRegex(ValueError, 'Wrong manifest'), bind(self.root, '0'*64):
            self.fail('Accepted a changed manifest')

    def test_added_file(self):
        with self.assertRaisesRegex(ValueError, 'tree changed'), bind(self.root, self.pin):
            (self.data.parent/'extra').touch()


if __name__ == '__main__':
    unittest.main()
