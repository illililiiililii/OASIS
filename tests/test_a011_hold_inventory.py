"""Read-only preflight must bind exact paths even when a stream is absent."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from check_a011_hold_inventory import described,inspect_tree,summary,directories,EMPTY_PATHS


class HoldFiles(TestCase):
    def test_all_nine_empty_files_need_an_entry_and_an_empty_digest(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            files={k:described(b'') for k in EMPTY_PATHS}
            for name in files:
                path=root/name
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(b'')
            self.assertEqual(len(directories(files)),15)
            self.assertEqual(len(summary(files).splitlines()),9)
            inspect_tree(root,files)
            path.write_bytes(b'wrong')
            with self.assertRaises(ValueError):inspect_tree(root,files)
            path.unlink()
            with self.assertRaises(ValueError):inspect_tree(root,files)
            path.mkdir()
            with self.assertRaises(ValueError):inspect_tree(root,files)

    def test_extras_changed_bytes_and_aliases_rejected(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            staged=root/'stage'
            staged.mkdir()
            data=staged/'first'
            data.write_bytes(b'123')
            files={'first':described(b'123')}
            before=summary(files)
            inspect_tree(staged,files)
            (staged/'unexpected').mkdir()
            with self.assertRaises(ValueError):inspect_tree(staged,files)
            inspect_tree(staged,files,['unexpected'])
            data.write_bytes(b'124')
            with self.assertRaises(ValueError):inspect_tree(staged,files,['unexpected'])
            data.write_bytes(b'123')
            (root/'other').hardlink_to(data)
            with self.assertRaises(ValueError):inspect_tree(staged,files,['unexpected'])
            self.assertEqual(summary(files),before)
