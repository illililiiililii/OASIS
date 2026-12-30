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

    def test_inventory_excludes_unverified_folders(self):
        kits = archive.sources()
        root = self.dir/'PC-Packages'
        for role,files in kits.items():
            for name,data in files.items():
                p = root/role/name
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(data)
            (root/role/archive.CHECKSUMS).write_bytes(archive.manifest(files))
        (root/'01-Enhanced').mkdir()
        result = archive.inventory(root,kits)
        self.assertEqual(list(result['checked']),['04-Gate0','05-SW-AAC'])
        self.assertEqual(result['present_unchecked'],['01-Enhanced'])
        self.assertEqual(result['absent'],['02-Base-PC-only','03-Restore','06-Field-Guide'])
        (root/'unknown').mkdir()
        self.assertRaises(ValueError,archive.inventory,root,kits)

    def test_missing_kit_role(self):
        kits = archive.sources()
        kits.pop('04-Gate0')
        self.assertRaises(ValueError,archive.require_kits,kits)

    def test_changed_kit_input_even_with_matching_manifest(self):
        kits = archive.sources()
        files = kits['05-SW-AAC']
        files[next(iter(files))] += b'changed'
        self.assertRaises(ValueError,archive.require_kits,kits)

    def test_original_kits(self):
        sources = archive.sources()
        archive.require_kits(sources)
        self.assertEqual([len(files) for files in sources.values()],[3,7])
        for files in sources.values():
            self.assertFalse(any('install.a' in p.lower() for p in files))
        self.assertEqual(len(set(archive.ROLES)),6)


if __name__=='__main__':
    unittest.main()
