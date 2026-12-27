import unittest
from oasis86_soak import report
from test_oasis85_soak import rows


def samples():
    r=rows()
    for x in r:
        x.update(blocked_resets=120,remaps85=60,
                 heaps86=dict(count=5,allocated=9216,committed=16384,reserved=131072,slack=7168))
    return r


class Heaps(unittest.TestCase):
    def test_missing_and_inconsistent(self):
        for key,value in (('count',0),('committed',8192),('slack',0),('reserved',False)):
            r=samples()
            r[1]['heaps86'][key]=value
            with self.assertRaises(ValueError):
                report(r,4,20)
        with self.assertRaises(ValueError):
            report(samples()[:-1],4,20)

    def test_extra_process_heap_pages(self):
        r=samples()
        for x in r[2:]:
            x['heaps86'].update(committed=20480,slack=11264)
            x['private']+=4096
        s=report(r,4,20)['process_heaps']
        self.assertEqual(s['private_less_heap_commit']['delta'],0)
        self.assertEqual(s['extra_commit']['delta'],4096)
        self.assertEqual(s['allocated']['delta'],0)
        self.assertEqual(s['slack']['delta'],4096)


if __name__=='__main__':
    unittest.main()
