"""Exact independent menu references from the local PC trial fixtures."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from av11_cold import reference


class Menu(unittest.TestCase):
    def test_stock_pair_and_candidate_are_distinct(self):
        root=Path(__file__).resolve().parents[2]/'Workspace/accel10'
        files=[root/k/'oem.png' for k in ('coldfour','coldret','cold11')]
        if not all(f.is_file() for f in files):
            self.skipTest('Private LCD fixtures required')
        a,b,c=files
        self.assertNotEqual(reference('rollback',a),reference('rollback',b))
        reference('candidate',c)
        for f in (a,b):
            with self.assertRaises(ValueError):
                reference('candidate',f)
        with self.assertRaises(ValueError):
            reference('rollback',c)
        with TemporaryDirectory() as tmp:
            bad=Path(tmp)/'altered.png'
            bad.write_bytes(a.read_bytes()+b'changed')
            with self.assertRaises(ValueError):
                reference('rollback',bad)
