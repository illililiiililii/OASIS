"""Tiny synthetic PC directories only."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import check_a011_pc_restore as pc


class Copies(TestCase):
    def setUp(self):
        area=TemporaryDirectory(prefix='a011-restore-')
        self.addCleanup(area.cleanup)
        self.root=Path(area.name).resolve()
        self.dest=self.root/'copy'
        self.specs={}
        for edition in ('base','enhanced'):
            src=self.root/edition
            src.mkdir()
            data=edition.encode('ascii')
            (src/'App').write_bytes(data)
            digest=sha256(data).hexdigest()
            files={'app':dict(bytes=len(data),sha256=digest)}
            listing=(digest+'  USB/App\n').encode()
            self.specs[edition]=(src,files,listing,{'app':('App',digest)})
        usage=patch.object(pc.shutil,'disk_usage')
        self.addCleanup(usage.stop)
        self.usage=usage.start().return_value
        self.usage.free=20<<30

    def test_reread_and_swapped_roles(self):
        result=pc.build(self.dest,self.specs)
        self.assertEqual(result,pc.verify(self.dest,self.specs))
        with self.assertRaises(FileExistsError):
            pc.build(self.dest,self.specs)
        base=self.dest/'base/USB/App'
        self.assertFalse(base.samefile(self.root/'base/App'))
        with self.assertRaises(ValueError):
            pc.verify(self.dest,dict(zip(self.specs,reversed(list(self.specs.values())))))
        base.write_bytes(b'fake')
        with self.assertRaises(ValueError):
            pc.verify(self.dest,self.specs)

    def test_shared_output_and_extras(self):
        pc.build(self.dest,self.specs)
        (self.root/'alias').hardlink_to(self.dest/'enhanced/USB/App')
        with self.assertRaises(ValueError):
            pc.verify(self.dest,self.specs)
        (self.dest/'unexpected').mkdir()
        with self.assertRaisesRegex(ValueError,'unexpected restore roles'):
            pc.verify(self.dest,self.specs)

    def test_capacity_and_input(self):
        self.usage.free=16<<30
        with self.assertRaisesRegex(ValueError,'storage hold'):
            pc.build(self.dest,self.specs)
        self.assertFalse(self.dest.exists())
        self.usage.free=20<<30
        (self.root/'base/App').write_bytes(b'fake')
        with self.assertRaisesRegex(ValueError,'source mismatch'):
            pc.build(self.dest,self.specs)
        self.assertFalse((self.dest/'base'/pc.CHECKSUMS).exists())

    def test_extra_path(self):
        spec=self.specs['base']
        spec[3]['app']=('../outside',spec[3]['app'][1])
        with self.assertRaisesRegex(ValueError,'invalid path'):
            pc.build(self.dest,self.specs)
