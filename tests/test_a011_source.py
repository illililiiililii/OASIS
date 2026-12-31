"""Verify historical builds stay local and bound to their own source."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import check_a011_source as src


class Sources(TestCase):
    def test_r4_is_byte_pinned(self):
        self.assertEqual(sha256(src.r4_source()).hexdigest(),src.PROJECTION_PIN[src.R4])
        with patch.object(src.ce,'ROOT',src.ROOT),src.pinned_r4():
            with self.assertRaisesRegex(ValueError,'private'):
                src.ce.build()

    def test_only_copy_changes(self):
        current=(src.ROOT/src.UNIT).read_bytes()
        with TemporaryDirectory(prefix='receiver188-') as tmp:
            root=Path(tmp).resolve()
            unit=root/src.UNIT
            unit.parent.mkdir(parents=True)
            unit.write_bytes(current)
            with patch.object(src.ce,'ROOT',root),patch.object(src.ce,'build',unit.read_bytes),src.pinned_r4():
                self.assertEqual(src.ce.build(),src.r4_source())
                unit.write_bytes(b'unknown')
                with self.assertRaises(AssertionError):src.ce.build()
        self.assertEqual((src.ROOT/src.UNIT).read_bytes(),current)

    def test_unreviewed_revision(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            p=root/src.UNIT
            p.parent.mkdir(parents=True)
            p.write_bytes(b'unknown')
            with patch.object(src,'ROOT',root),self.assertRaises(ValueError):src.r4_source()
        with self.assertRaises(ValueError):src.installed_r4('Fixed')
