"""Guard historical rear comparisons. Never generate a replacement camera trace."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import check_a011_wait as wait


class Comparison(TestCase):
    def test_match_saved_r6_report(self):
        old=json.loads((wait.DOC/'a011-r6-wait.json').read_bytes())
        self.assertEqual(json.loads(json.dumps(wait.installed_r6())),old)

    def test_no_inherited_receipt(self):
        raw=(wait.DOC/'a011-r6-camera.json').read_bytes()
        with TemporaryDirectory() as folder,patch.object(wait,'DOC',Path(folder)), \
             patch.object(wait,'inspect',side_effect=AssertionError('too early')) as check:
            for name,rev,undo in (('a011-r9-camera','r9',False),('a011-r9-undo-camera','r9',True),
                                  ('a011-r8-camera','r8',False),('a011-r8-undo-camera','r8',True),
                                  ('a011-r7-camera','r7',False),('a011-r7-undo-camera','r7',True),
                                  ('a011-r6-undo-camera','r6',True)):
                path=Path(folder)/(name+'.json')
                with self.assertRaises(FileNotFoundError):
                    wait.installed(rev,restored=undo)
                path.write_bytes(raw)
                with self.assertRaises(AssertionError):
                    wait.installed(rev,restored=undo)
            check.assert_not_called()
            for args in (('r5',False),('R7',True),('r7',1)):
                with self.assertRaises(ValueError):
                    wait.installed(args[0],restored=args[1])
