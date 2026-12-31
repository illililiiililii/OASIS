from hashlib import sha256
from io import BytesIO
from unittest import TestCase

from check_a011_wim import compare,parse_listing,stream_hash,unique_size


def listing(name,**fields):
    row={'Path':name,'Folder':'-','Size':'4','Links':'2','Alternate Stream':'-',
         'Alternate Streams':'','Link':'','NT Security':'','iNode':'','Short Name':''}
    return ('\r\r\n'.join(k+' = '+v for k,v in (row|fields).items())+'\r\r\n\r\r\n').encode()


class Wim(TestCase):
    def setUp(self):
        entry=4,sha256(b'test').hexdigest()
        self.files={'01/file':entry,'03/file':entry}
        self.dirs={'01','03'}
        self.raw=b''.join(listing(d,Folder='+',Size='',Links='')+
                          listing(d+'\\file') for d in sorted(self.dirs))

    def test_shared_payload_has_independent_paths(self):
        self.assertEqual(unique_size(self.files),4)
        compare(self.files,self.dirs,parse_listing(self.raw))
        with self.assertRaises(ValueError):unique_size(self.files|{'other':(7,self.files['01/file'][1])})
        for raw in (self.raw.replace(b'03\\file',b'02\\file'),self.raw.replace(b'Links = 2',b'Links = 1'),
                    self.raw.replace(b'Size = 4',b'Size = 5'),self.raw+listing('outside')):
            with self.assertRaises(ValueError):compare(self.files,self.dirs,parse_listing(raw))

    def test_no_hidden_paths_or_hardlinks(self):
        for changed in ('x:alt','..\\file','A/other','a*',r'C:\outside',r'\root','folder.'):
            with self.assertRaises(ValueError):parse_listing(listing(changed))
        for fields in ({'Alternate Stream':'+'},{'Alternate Streams':'1'},{'Link':'other'},
                       {'iNode':'99'},{'Short Name':'Alias'},{'NT Security':'123'}):
            with self.assertRaises(ValueError):parse_listing(listing('item',**fields))
        with self.assertRaises(ValueError):parse_listing(listing('file')+listing('FILE'))

    def test_hash_every_extracted_file_not_just_the_list(self):
        stream_hash(BytesIO(b'test'),self.files['01/file'])
        for block in (b'',b'tes',b'test!',b'Test'):
            with self.assertRaises(ValueError):stream_hash(BytesIO(block),self.files['03/file'])
