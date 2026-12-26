import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from oasis85_compare import compare


class Compare(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a,self.b=[Path(tmp.name)/x for x in ('a','b')]
        self.rows=[dict(session=i,seconds=i,matched=513*i+i*(i-1)//2,flush=False,
                        max_heap=100,max_commit=65536,private=100000,
                        host=dict(code=i*10,regions=7,writable=12,blocks=99))
                   for i in range(1,7)]
        self.a.write_text(self.encode(self.rows[:4]))
        self.control=[dict(r,flush=r['session']%2==0) for r in self.rows]
        self.b.write_text(self.encode(self.control)+'detached\n')

    def encode(self,rows):
        return ''.join(json.dumps(r)+'\n' for r in rows)

    def test_truncated_baseline_is_not_success(self):
        out=compare(self.a,self.b,2)
        self.assertEqual((out['common'],out['matched']),(4,2058))
        self.assertEqual(out['baseline']['mean_code_delta'],10)
        self.assertFalse(out['baseline']['detached'])
        self.assertEqual(out['control']['completed'],6)

    def test_require_detach(self):
        self.b.write_text(self.encode(self.control))
        with self.assertRaises(ValueError):
            compare(self.a,self.b,2)

    def test_detect_gap_or_bad_measurement(self):
        for k,v in [('seconds',0),('matched',512),('session',2),('max_heap',65537),('flush',True)]:
            with self.subTest(field=k),self.assertRaises(ValueError):
                self.a.write_text(self.encode([dict(self.rows[0],**{k:v})]+self.rows[1:]))
                compare(self.a,self.b,2)
