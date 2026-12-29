"""Closed normal-menu rollback candidates. No disk I/O in these layout checks."""
import unittest
from check89_layout import BLOCKS, END, plan
from check89_inputs import FACTORY_CONTACT
from check89_sync import contact


def chain(fragments):
    return [n for first,count in fragments for n in range(first,first+count)]


class Restored(unittest.TestCase):
    def test_normal_pairs(self):
        for key, split in [('Restore90', [(322422,1501),(324892,68324)]),
                           ('FirstRestore90', [(323391,69825)])]:
            original = chain([(244637,17763),(264448,51993),(316448,2339),(322420,1)]+split+
                             [(394624,27),(394752,941),(5,1501),(11480,1223),(14408,52),(14732,7102)])
            self.assertEqual(contact(key), FACTORY_CONTACT)
            before = original.copy()
            result = plan(original,322422,'restore90')
            self.assertEqual(original, before)
            self.assertEqual(result,list(range(322422,322422+BLOCKS)))
            self.assertLess(result[-1],END)
            with self.assertRaises(ValueError):
                plan(original,322421,'restore90')
            with self.assertRaises(ValueError):
                plan(original[:-1],322422,'restore90')
            original[1] = original[0]
            with self.assertRaises(ValueError):
                plan(original,322422,'restore90')
