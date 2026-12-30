"""PC-only archive integrity and isolation. All negative fixtures are disposable."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import oasis91_archive as archive


class Archive(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.expected = {'SW/USB/OASIS43/example.bin':b'model', 'AAC/USB/OASIS43/log':b'initial'}
        for key,data in self.expected.items():
            p = self.dir/key
            p.parent.mkdir(parents=True)
            p.write_bytes(data)
        self.manifest = self.dir/archive.CHECKSUMS
        self.manifest.write_bytes(archive.manifest(self.expected))

    def check(self):
        return archive.verify(self.dir,self.expected)

    def test_reread(self):
        self.assertEqual(self.check()['files'],2)
        self.assertEqual(self.check()['bytes'],12)

    def test_missing(self):
        (self.dir/next(iter(self.expected))).unlink()
        self.assertRaises(ValueError,self.check)

    def test_mixed(self):
        (self.dir/'install.a').write_bytes(b'fixture')
        self.assertRaises(ValueError,self.check)

    def test_empty_extra_directory(self):
        (self.dir/'Restore').mkdir()
        self.assertRaises(ValueError,self.check)

    def test_manifest(self):
        self.manifest.write_bytes(b'incomplete')
        self.assertRaises(ValueError,self.check)

    def test_rewritten_manifest_cannot_authorize_replacement(self):
        key = next(iter(self.expected))
        (self.dir/key).write_bytes(b'other')
        self.manifest.write_bytes(archive.manifest({**self.expected,key:b'other'}))
        self.assertRaises(ValueError,self.check)

    def test_shared_file(self):
        (self.dir/'copy').hardlink_to(self.dir/next(iter(self.expected)))
        self.assertRaises(ValueError,self.check)

    def test_original_kits(self):
        sources = archive.sources()
        self.assertEqual([len(files) for files in sources.values()],[3,7])
        for files in sources.values():
            self.assertFalse(any('install.a' in p.lower() for p in files))
        self.assertEqual(len(set(archive.ROLES)),6)


if __name__=='__main__':
    unittest.main()
