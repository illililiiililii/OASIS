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

    def test_same_size_arenas_are_aggregated_and_all_rows_required(self):
        r=samples()
        with self.assertRaises(ValueError):
            report(r,4,20,require_ranges=True)
        for x in r:
            x['memory85']['arenas86']=[dict(span=4<<20,committed=4096,pieces=1)]
        r[2]['memory85']['arenas86'].append(dict(span=4<<20,committed=8192,pieces=2))
        r[2]['private']+=8192
        r[2]['memory85']['writable']+=8192
        stats=report(r,4,20)['private_ranges']
        step=stats['largest_step']
        self.assertEqual((step['large'],step['small'],step['heap_used']),(8192,0,0))
        self.assertEqual(step['by_reservation_bytes'],{'4194304':8192})
        self.assertEqual(stats['private_peak_cycle'],3)
        del r[-1]['memory85']['arenas86']
        with self.assertRaises(ValueError):
            report(r,4,20)

    def test_invalid_or_double_counted_commit(self):
        for changes in (dict(span=1<<20),dict(pieces=0),dict(pieces=True),
                        dict(committed=4097),dict(committed=40960),dict(origin=0)):
            r=samples()
            for x in r:
                a=dict(span=4<<20,committed=4096,pieces=1)
                a.update(changes)
                x['memory85']['arenas86']=[a]
            with self.assertRaises(ValueError):
                report(r,4,20)


if __name__=='__main__':
    unittest.main()
