import unittest
from check89_wake import jobs


def fixture(order):
    meta={74:(1,212),110:(1,202),111:(1,1),112:(0,0),78:(1,202),
          79:(1,4096),113:(0,0),11:(4096,7)}
    return [(i*100,i*3,k,4,*meta[k],0,0) for i,k in enumerate(order)]


class Wake(unittest.TestCase):
    def test_owner_then_worker(self):
        rows,tail=jobs(fixture([74,110,111,112,78,79,113,11,112]))
        self.assertEqual(tail,1)
        self.assertEqual(rows[0]['wake'],12)
        self.assertEqual(rows[0]['after_signal'],3)
        self.assertEqual(rows[0]['worker_first'],0)

    def test_wake_before_signal_returns_and_done_return_crossing_next_job(self):
        rows,tail=jobs(fixture([74,110,112,78,79,111,11,74,110,111,113,112,78,79,113,11]))
        self.assertEqual(tail,0)
        self.assertEqual(rows[0]['after_signal'],0)
        self.assertEqual(rows[0]['in_signal'],3)
        self.assertEqual(rows[0]['published_first'],1)
        self.assertEqual(rows[0]['worker_first'],1)
        self.assertEqual(rows[1]['after_signal'],6)

    def test_missing_duplicate_wake_and_bad_order(self):
        for middle in ([111],[112,112,111],[112,78,111]):
            with self.assertRaises((ValueError,AssertionError)):
                jobs(fixture([74,110,*middle,78,79,113,11]))
        with self.assertRaises(AssertionError):
            jobs(fixture([74,110,112,78,79,11,111,113]))

class EventBoundaries(unittest.TestCase):
    def watch(self):
        from unittest.mock import Mock,patch
        from check89_edges import Edges,SITES,R
        words={p:b'abcd' for p in SITES}
        self.rows=[]
        self.cpu=Mock()
        base=0x1000000
        self.mem={base+p:v for p,v in words.items()}
        self.mem[0x4020]=b'\x01\0\0\0'
        with patch('check89_edges.verified',return_value=words):
            e=Edges(None,Mock(add=lambda *a:self.rows.append(a)))
        self.edges=e
        read=lambda a,n:self.mem.get(a)
        e.install(self.cpu,base,read)
        with self.assertRaises(ValueError):e.install(self.cpu,base,read)
        regs={R+1:3,R+9:0x4000,R+6:202}
        self.cpu.reg_read.side_effect=regs.__getitem__
        self.assertEqual(self.cpu.ctl_remove_cache.call_count,4)
        def hit(which,result):
            regs[R]=result
            self.cpu.hook_add.call_args_list[which].args[1](self.cpu,base+SITES[which],4,None)
        return hit

    def test_scalar_events_while_blocked(self):
        hit=self.watch()
        hit(2,258)
        for _ in range(66):
            hit(0,0x800f)
            hit(2,0)
            hit(1,1)
            hit(3,1)
        hit(2,0)
        self.assertEqual(self.rows[:4],[(110,4,1,202),(112,4,0,0),(111,4,1,1),(113,4,0,0)])
        self.assertEqual(self.edges.finish()['hits'],[66,66,67,66])
        self.assertEqual(self.edges.finish()['wait_timeouts'],1)

    def test_unexpected_mapping_or_result_never_accepted(self):
        hit=self.watch()
        with self.assertRaises(AssertionError):hit(2,0xffffffff)
        with self.assertRaises(AssertionError):hit(1,1)
        with self.assertRaises(AssertionError):hit(3,0)
        with self.assertRaises(AssertionError):self.edges.finish()
        self.mem.clear()
        with self.assertRaises(ValueError):hit(0,1)
