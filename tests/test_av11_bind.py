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
        self.meta.write_text(json.dumps({'files': {'app.hdr': {'bytes': 3, 'sha256': sha256(b'abc').hexdigest()}}}))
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

    def test_same_length_substitution(self):
        self.data.write_bytes(b'xyz')
        with self.assertRaisesRegex(ValueError, 'file hash'), bind(self.root, self.pin):
            self.fail('Same-size substitution accepted')
        self.data.write_bytes(b'abc')

    def test_directory_rename(self):
        nested = self.data.parent/'GD13MY'
        nested.mkdir()
        self.data.rename(nested/self.data.name)
        self.meta.write_text(self.meta.read_text().replace('app.hdr', 'gd13my/app.hdr'))
        with bind(self.root, sha256(self.meta.read_bytes()).hexdigest()):
            for folder in (nested, nested.parent, self.root):
                with self.assertRaises(PermissionError):
                    folder.rename(folder.with_suffix('.moved'))
        nested.rename(nested.with_suffix('.moved'))

    def test_transient(self):
        for nested in (False, True):
            folder = self.data.parent
            if nested:
                folder = folder/'child'
                folder.mkdir()
            with self.assertRaisesRegex(ValueError, 'tree changed'), bind(self.root, self.pin) as check:
                check()
                transient = folder/'temporary.dat'
                transient.write_bytes(b'x')
                transient.unlink()
                with self.assertRaisesRegex(ValueError, 'tree changed'):
                    check()

    def test_exit_during_change(self):
        with self.assertRaisesRegex(ValueError, 'tree changed'), bind(self.root, self.pin):
            extra = self.data.parent/'temporary'
            extra.mkdir()
            extra.rmdir()
            raise SystemExit(0)

    def test_mapping(self):
        import mmap
        with self.data.open('r+b') as stream:
            view = mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_WRITE)
        with view, self.assertRaises(PermissionError), bind(self.root, self.pin):
            self.fail('Accepted writable mapping')

    def test_added_file(self):
        with self.assertRaisesRegex(ValueError, 'tree changed'), bind(self.root, self.pin):
            (self.data.parent/'extra').touch()


if __name__ == '__main__':
    unittest.main()
