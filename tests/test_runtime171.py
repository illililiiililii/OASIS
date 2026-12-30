"""Use only previously reviewed OASIS SW builds. No media writes."""
from hashlib import sha256
import unittest

from oasis91_runtime import DYNAMIC,SYMBOLS,require_sw,review_sw


class Runtime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        modules={}
        for path,pin in DYNAMIC.items():
            if path.name in SYMBOLS or path.name=='i30usb.dll':
                data=path.read_bytes()
                if sha256(data).hexdigest()!=pin:
                    raise ValueError('wrong fixture')
                modules[path.name]=data
        cls.driver=modules.pop('i30usb.dll')
        cls.providers=modules

    def test_original(self):
        self.assertEqual(require_sw(self.driver,self.providers),
                         dict(matched=True,missing=[],providers=2,required=9))

    def test_provider_set(self):
        for name in SYMBOLS:
            providers=self.providers.copy()
            original=providers.pop(name)
            self.assertRaises(ValueError,require_sw,self.driver,providers)
            providers[name]=original[:-1]
            self.assertRaises(ValueError,require_sw,self.driver,providers)
        self.assertRaises(ValueError,require_sw,self.driver,dict(self.providers,other=b''))
        self.assertRaises(ValueError,require_sw,b'',self.providers)

    def test_loader_references_must_be_mapped(self):
        for dll,names in SYMBOLS.items():
            for item in ('\\DiskA\\Application\\NAVI\\'+dll,*names):
                with self.subTest(item=item):
                    raw=(item+'\0').encode('utf-16le')
                    mock=self.driver.replace(raw,bytes(len(raw)))+raw
                    self.assertEqual(review_sw(mock,self.providers)['missing'],[item])
                    self.assertRaisesRegex(ValueError,'incomplete SW',require_sw,mock,self.providers)
