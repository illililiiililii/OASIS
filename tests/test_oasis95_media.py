"""Local, synthetic tests. No removable media or device handles."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from hashlib import sha256
import json

from oasis95_media import PINS, COMPONENTS, MODELS, audit
from check_oasis95_stage import receipt


class Readback(TestCase):
    def test_role_pins(self):
        self.assertEqual(PINS['enhanced'][1],receipt()['pins'][0])
        self.assertEqual(PINS['restore'][1],receipt()['rollback_pins'][0])

    def make(self, wrong=False):
        td=TemporaryDirectory()
        self.addCleanup(td.cleanup)
        kit=Path(td.name).resolve()
        p=kit/'unit'
        source=p/'USB'
        mock=kit/'simulated'
        files={f'f{i}':bytes([i]) for i in range(41)}
        for model in MODELS:
            flag=int(model!='GD13MY' or wrong)
            text=''.join(f'[{c}]\ninstall={1 if c=="app" else flag}\nformat={flag}\n' for c in COMPONENTS)
            files[model+'/install.ini']=(text+'[option]\npartitioning=0\n').encode()
        index={}
        for name,data in files.items():
            for base in [source,mock]:
                dest=base/name
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(data)
            index[name.casefold()]=dict(bytes=len(data),sha256=sha256(data).hexdigest())
        metadata=json.dumps({'files':index}).encode()
        (p/'manifest.json').write_bytes(metadata)
        m=patch.dict(PINS,{'enhanced':('unit',sha256(metadata).hexdigest())})
        m.start()
        self.addCleanup(m.stop)
        return kit,mock

    def test_copies(self):
        kit,mock=self.make()
        a=audit(kit,'enhanced')
        b=audit(kit,'enhanced',mock)
        self.assertEqual(b,a|{'external_comparison':True})
        self.assertEqual(a['unsafe_other_models'],['GD','GD14MY'])
        self.assertEqual(a['installation'],'HOLD')
        with self.assertRaises(ValueError):audit(kit,'enhanced',kit/'unit/USB')
        extra=mock/'OASIS43'
        extra.mkdir()
        with self.assertRaises(ValueError):audit(kit,'enhanced',mock)
        extra.rmdir()
        (mock/'f1').write_bytes(b'X')
        with self.assertRaises(ValueError):audit(kit,'enhanced',mock)
        (mock/'f1').unlink()
        with self.assertRaises(ValueError):audit(kit,'enhanced',mock)

    def test_wrong_model_settings(self):
        kit,mock=self.make(True)
        with self.assertRaises(ValueError):audit(kit,'enhanced',mock)
