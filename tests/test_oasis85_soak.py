import unittest
from oasis85_soak import report


def rows():
    return [dict(cycle=i,elapsed=i*35,retired=20,released84=7,read=32,w1c=32,
                 transfers=1280,distinct_reads=1280,already_pending=0,
                 clear_without_distinct_read=0,private=99999,rss=80000,handles=229,
                 threads=1,python_threads=1,
                 memory85=dict(writable=32768,code=4096,other=0,blocks=9000,regions=40),
                 heap85=dict(allocated=8192,committed=12288,reserved=65536,slack=4096))
            for i in range(1,5)]


class Accounting(unittest.TestCase):
    def test_differentiate_slack(self):
        r=rows()
        r[-1]['heap85'].update(committed=20480,slack=12288)
        stats=report(r,4,20,heap=True)
        self.assertEqual(stats['resources']['allocated']['peak'],8192)
        self.assertEqual(stats['resources']['slack']['peak'],12288)
        self.assertEqual(stats['released_objects'],28)

    def test_invalid_observations(self):
        for key,bad in [('allocated',0),('reserved',100),('committed',8193),('slack',True)]:
            r=rows()
            r[2]['heap85'][key]=bad
            with self.assertRaises(ValueError):
                report(r,4,20,heap=True)
        for key in ['released84','remaps85','w1c']:
            r=rows()
            r[1][key]=2
            with self.assertRaises(ValueError):
                report(r,4,20,heap=True)

    def test_trim_schedule(self):
        r=rows()
        r[3]['trim85']=dict(before=16384,after=20480,post=dict(writable=36864))
        with self.assertRaises(ValueError):
            report(r,4,20,heap=True,trim=2)
        stats=report(r,4,20,heap=True,trim=4)
        self.assertEqual(stats['trim'][0]['released'],-4096)
