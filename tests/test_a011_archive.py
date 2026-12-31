"""Reject mixed inventories and linked delivery trees using small local inputs."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from check_a011_archive import APP,compare_sets,reread


class Inventory(unittest.TestCase):
    def test_role_differences(self):
        trees=[]
        for i in range(4):
            files={k:i for k in APP}
            files['gd13my/install.ini']=i//2
            files.update({str(k):0 for k in range(39)})
            trees.append(files)
        compare_sets(trees)
        for mutant in (trees[:-1],trees[:3]+[trees[2]],trees[:1]+[trees[2],trees[1],trees[3]],
                       [*trees[:3],trees[3]|{'17':1}]):
            with self.assertRaises(ValueError):
                compare_sets(mutant)

    def test_independent_delivery_only(self):
        with TemporaryDirectory() as name:
            root=Path(name).resolve()
            usb=root/'USB'
            usb.mkdir()
            maps=usb/'COMMON'
            maps.mkdir()
            path=maps/'MAP.spd.000'
            path.write_bytes(b'map')
            digest=sha256(b'map').hexdigest()
            meta={'common/map.spd.000':dict(bytes=3,sha256=digest)}
            self.assertEqual(reread(usb,meta),(digest+'  USB/COMMON/MAP.spd.000\n').encode())
            with self.assertRaises(ValueError):
                reread(usb,meta,source=True)
            path.write_bytes(b'bad')
            with self.assertRaisesRegex(ValueError,'content mismatch'):
                reread(usb,meta)
            path.write_bytes(b'map')
            (root/'alias').hardlink_to(path)
            with self.assertRaisesRegex(ValueError,'invalid file type'):
                reread(usb,meta)
            path.unlink()
            with self.assertRaisesRegex(ValueError,'incomplete'):
                reread(usb,meta)
            (usb/'extra').write_bytes(b'extra')
            with self.assertRaisesRegex(ValueError,'unexpected'):
                reread(usb,meta)


if __name__=='__main__':
    unittest.main()
