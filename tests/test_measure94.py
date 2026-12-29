"""Offline accounting checks only. No Windows endpoint or phone."""
from unittest import TestCase
from check94_period_report import inspect,calculate
from check94_usage import calculate as usage


def sample():
    return dict(begin=1,end=1.19,states=[5]*10+[7]*5+[2]*5,n=20,spacing_us=[10000]*19,
                read_us=202,bt=15,ce=10,device=15,bt_out=15,ce_out=5,both_out=5,
                touch=7,t=5,lcd=22,video=25)


class Observations(TestCase):
    def test_exact_bits(self):
        inspect(sample())
        for key,value in [('states',[5]*20),('states',[8]*20),('n',19),('ce_out',10),
                          ('spacing_us',[10000]*18),('end',2),('bt_out',14),('both_out',4)]:
            with self.subTest(key=key),self.assertRaises(AssertionError):
                inspect(sample()|{key:value})

    def test_counters_require_the_same_session(self):
        config=dict(default_100ns=100000,minimum_100ns=30000,delay=.01)
        source={5:[5,123,7,0,22,0,0,0,0,1,1,1,0,0]}
        items=[sample(),sample()|dict(begin=1.2,end=1.39)]
        self.assertEqual(calculate(config,items,source)['totals']['both_out'],10)
        for i in (2,4,10,12):
            ref={5:source[5].copy()}
            ref[5][i]+=1
            with self.assertRaises(AssertionError):
                calculate(config,items,ref)

    def test_window_interval(self):
        records=[]
        data={}
        for i in range(3):
            data[10+i*10]=[10+i*10,32768*i,5,0,20*i,0,0,0,0,1,1,1,0,0]
            cpu=dict(handles=50,threads=4,mib=21,ui=i/2,top=i*7,cpu=i*8,process_cpu=i*9,minimized=False)
            records.append(dict(guest=10+i*10,wall=10*i,lcd=20*i,video=21*i,
                                display=[10+i*10,17,1],load=[20]*12,window=cpu,levels=cpu))
        x=usage(records,data)
        self.assertEqual(x['main']['cpu_pct'],90)
        self.assertEqual(x['main']['ui_pct'],5)
        self.assertEqual(x['guest_rate'],.1)
        self.assertEqual(x['ui_fps'],1.7)
        self.assertEqual(x['delayed'],[])
        records[2]['lcd']=39
        self.assertRaises(AssertionError,usage,records,data)
