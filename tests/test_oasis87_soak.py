import unittest
from unittest.mock import patch

from oasis87_endpoints import evidence, summarize
from oasis87_soak import inspect


def trial():
    row={'command':0x803,'opt_licfg':{'0000/100':1,'0800/000':1,'0000/000':1},
         'channels':[dict(transfers=3),{},{},{}],'last':[],'traffic':{},
         'licfg_reply':'0000','readback':{'post_poll_mar83':1,'post_poll_surface':0}}
    return dict(retired=1,verified=True,qdma=[row])


def sample(t):
    return dict(seconds=t,other=[],handles=12,private=131072)


class Endpoints(unittest.TestCase):
    def test_disappeared_tid_is_not_retained(self):
        from types import SimpleNamespace as Obj
        from oasis87_threads import Probe
        main=Obj(id=-1)
        other=Obj(id=-2,user_time=1,system_time=1)
        threads=[main,other]
        probe=Probe.__new__(Probe)
        probe.proc=Obj(threads=lambda:threads,num_handles=lambda:1,memory_info=lambda:Obj(private=1))
        probe.main,probe.t0,probe.serial,probe.epochs=-1,0,0,{}
        probe.module=lambda tid:'local'
        self.assertEqual(probe.snapshot()['other'][0]['sample_id'],1)
        self.assertEqual(probe.snapshot()['other'][0]['sample_id'],1)
        threads.pop()
        self.assertEqual(probe.snapshot()['other'],[])
        self.assertEqual(probe.epochs,{})
        threads.append(other)
        self.assertEqual(probe.snapshot()['other'][0]['sample_id'],2)

    def test_command_bits_are_independent(self):
        s=evidence(trial())
        self.assertEqual((s['normal'],s['dma_true'],s['both_dma_bits']),(2,1,1))
        self.assertEqual((s['gem_false_at_reply'],s['no_surface_read_after_poll']),(1,1))
        series=[dict(endpoints87=s,retired=1)]*2
        self.assertEqual(summarize(series)['descriptors'],6)
        for bad in (dict(normal=0),dict(early=2),dict(dma_true=True),dict(pictures=0),
                    dict(both_dma_bits=2),dict(transfer_commands=0),dict(gem_false_at_reply=2)):
            with self.assertRaises(ValueError):
                summarize(series+[dict(endpoints87=dict(s,**bad),retired=1)])
        with self.assertRaises(ValueError):
            summarize(series+[dict(retired=1)])

    def test_require_full_descriptor_set(self):
        replay=trial()
        replay['qdma'][0]['channels'][0]['transfers']+=1
        with self.assertRaises(ValueError):
            evidence(replay)
        r=trial()
        r['verified']=False
        with self.assertRaises(ValueError):
            evidence(r)

    @patch('oasis87_soak.report',return_value={})
    def test_idle_is_separate(self,_):
        tail=[sample(x+5) for x in (0,1,5,15,35,65)]
        row=dict(threads87=sample(5),idle87=tail,retired=1,endpoints87=evidence(trial()))
        row['threads87']['other']=[dict(sample_id=1,python=False,cpu_ms=5,module='test')]
        result=inspect([row],1)['host_observation']
        self.assertEqual(result['native_entry_samples'],{'test':1})
        self.assertEqual(result['release_elapsed_seconds'],5)
        for other in (tail[:-1],tail[:-1]+[sample(69)],tail[:-1]+[sample(19)]):
            with self.assertRaises(ValueError):
                inspect([dict(row,idle87=other)],1)
        row['threads87']['other'][0]['python']=True
        with self.assertRaises(ValueError):
            inspect([row],1)
