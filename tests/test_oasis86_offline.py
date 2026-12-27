"""PC copies must have no missing links, external payloads or unsigned templates."""
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import oasis86_offline as offline


class Operator(TestCase):
    def test_independent_reference_and_pins(self):
        with TemporaryDirectory() as tmp,patch.object(offline,'WORK',Path(tmp)):
            (Path(tmp)/'astra86').mkdir()
            root=offline.make('Field86test')
            manifest=root/'local-files.json'
            pins=json.loads(manifest.read_bytes())
            self.assertEqual(offline.verify(root.name),len(pins)+1)
            self.assertEqual(set(pins),{p.name for p in root.iterdir() if p!=manifest})
            for phase in offline.PHASE:
                name=phase+'.json'
                self.assertEqual(pins[name],sha256((root/name).read_bytes()).hexdigest())
            for name in pins:
                p=root/name
                if p.suffix in ('.md','.html'):
                    text=p.read_text(encoding='utf-8-sig')
                    for url in re.findall(r'(?:href="|src="|\]\()([^")]+)',text):
                        if ':' not in url:
                            self.assertIn(url,pins)
            with self.assertRaises(FileExistsError):
                offline.make(root.name)
            not_expected=root/'install.a'
            not_expected.write_bytes(b'')
            with self.assertRaises(ValueError):
                offline.verify(root.name)
            not_expected.unlink()
            name='install-pre.json'
            raw=(root/name).read_bytes().replace(b'UNKNOWN',b'PASS')
            (root/name).write_bytes(raw)
            pins[name]=sha256(raw).hexdigest()
            manifest.write_text(json.dumps(pins,sort_keys=True,indent=2))
            with self.assertRaises(ValueError):
                offline.verify(root.name)

    def test_require_local_fresh_tag(self):
        for bad in ('../Field86','other','Field86/test','C:/Field86'):
            with self.assertRaises(ValueError):
                offline.contents(bad)
