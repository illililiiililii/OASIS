"""No media. Check assignment errors on a small in-memory tree."""
from hashlib import sha256
from unittest import TestCase
from check_a011_delivery import parse,changes,APP


class Lists(TestCase):
    def setUp(self):
        keys=sorted(APP|{f'common/p{i}' for i in range(40)})
        self.expected={k:{'sha256':sha256(k.encode()).hexdigest()} for k in keys}
        self.lines=[f"{v['sha256']}  USB/{k}\n".encode() for k,v in self.expected.items()]
        self.staged=parse(b''.join(self.lines),self.expected)

    def test_bad_lists(self):
        first=self.lines[0]
        for item in (b'',first+first,first.replace(b'common',b'COMMON')+first,
                     first[:64]+b'  USB/../map\n',first.replace(b'USB/',b'USB//'),
                     first.replace(b'USB/',b'USB/C:/'),first.replace(b'USB/',b'USB\\'),
                     self.lines[1][:64]+first[64:]):
            with self.subTest(item=item),self.assertRaises(ValueError):
                parse(item+b''.join(self.lines[1:]),self.expected)

    def test_wrong_role_or_path(self):
        restore=self.staged
        upgrade={k:(p,'1'*64 if k in APP else h) for k,(p,h) in restore.items()}
        self.assertEqual(changes(restore,upgrade,False),sorted(APP))
        self.assertEqual(changes(restore,restore,True),[])
        for data,rollback in ((upgrade,True),(restore,False),
                              (upgrade|{'common/p1':('common/p1','f'*64)},False),
                              (upgrade|{'common/p1':('Common/p1',restore['common/p1'][1])},False)):
            with self.assertRaises(ValueError):
                changes(restore,data,rollback)
