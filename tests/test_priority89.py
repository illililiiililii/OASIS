"""Compare the two PC-only archives, never run the installer here."""
import unittest
from check89_priority import ahead,checked,PIN,UP,FOLDERS,PINS,WORK,WITNESS
from check89_factory_cycle import selection,read,digest,budget_for
from oasis89_delta import BACKGROUND,MANAGER
from build_gd13my_diska import app_files


class Order(unittest.TestCase):
    def test_no_unreviewed_archive(self):
        with self.assertRaises(ValueError):
            ahead((bytes(512),bytes(512)))

    def test_paths(self):
        w,folders,pins,archives,patch=selection('priority')
        self.assertEqual((w,folders,pins),(WORK,(UP,FOLDERS[1]),(WITNESS,PINS[1])))
        self.assertEqual(archives[0],PIN)
        self.assertEqual(pins[0][1],PINS[0][1])
        self.assertEqual(budget_for('priority'),budget_for(True))
        self.assertEqual(len(patch),12)
        self.assertTrue({MANAGER,BACKGROUND}<=patch)

    @unittest.skipUnless((UP/'installed.json').is_file(),'requires local PC archive')
    def test_pinned_bytes(self):
        self.assertEqual(tuple(digest(UP/(k+'.json')) for k in ('manifest','installed')),WITNESS)
        saved=read(UP/'USB/GD13MY',PIN)
        self.assertEqual(checked(0),saved)
        self.assertEqual([name.casefold() for name,_ in app_files(*saved)][:2],[MANAGER,BACKGROUND])
        with self.assertRaises(ValueError):
            ahead(saved)
