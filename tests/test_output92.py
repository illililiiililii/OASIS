from types import SimpleNamespace
from unittest import TestCase

from check92_output import FLOOR, identity, pick, signals


def volume(mute=False,level=.8):
    return SimpleNamespace(GetMute=lambda:mute,GetMasterVolume=lambda:level,GetMasterVolumeLevelScalar=lambda:level)


def session(process,name,key,state=1):
    return SimpleNamespace(ProcessId=process,DisplayName=name,State=state,
                           InstanceIdentifier=key,SimpleAudioVolume=volume())


class Route(TestCase):
    def setUp(self):
        self.ce=session(1,'','ce',0)
        self.bt=session(2,'(example A2DP SNK)','sink')
        self.speakers=SimpleNamespace(id='main',EndpointVolume=volume())
        self.sessions=[self.ce,self.bt]

    def test_distinct_sources(self):
        self.assertEqual(pick([*self.sessions,session(3,'(example A2DP SNK)','unrelated')],1,2),(self.bt,self.ce))
        self.assertEqual(identity(self.speakers,(self.bt,self.ce)),('main','sink','ce'))
        self.bt.State=2
        self.assertRaises(ValueError,pick,self.sessions,1,2)

    def test_ambiguous(self):
        for sessions in ([],[self.ce],[self.bt],[*self.sessions,self.ce],[*self.sessions,self.bt]):
            self.assertRaises(ValueError,pick,sessions,1,2)
        self.assertRaises(ValueError,pick,self.sessions,1,1)
        self.bt.InstanceIdentifier=''
        self.assertRaises(ValueError,pick,self.sessions,1,2)

    def test_muted_or_invalid(self):
        for v in (volume(mute=True),volume(level=0),volume(level=1.1),volume(level=float('nan'))):
            for target,field in ((self.ce,'SimpleAudioVolume'),(self.bt,'SimpleAudioVolume'),
                                 (self.speakers,'EndpointVolume')):
                setattr(target,field,v)
                self.assertRaises(ValueError,identity,self.speakers,self.sessions)
                setattr(target,field,volume())

    def test_only_time_matched_hits(self):
        self.assertEqual(signals([(1,0,0),(0,1,0),(0,0,1),(FLOOR,0,1),(0,.1,.1),(.1,0,.1),(.1,.1,1)]),
                         dict(bt=3,ce=3,device=5,bt_out=2,ce_out=2,both_out=1))
        for invalid in ([],[(0,0,-1)],[(1.1,0,0)],[(0,float('nan'),0)]):
            self.assertRaises(ValueError,signals,invalid)

    def test_only_consistent_bins(self):
        from check92_output_report import verify
        row=dict(begin=10,end=11.3,n=20,bt=19,ce=0,device=19,bt_out=18,ce_out=0,both_out=0)
        verify(row)
        for key,value in (('n',0),('device',21),('ce',1),('bt_out',17),('ce_out',1),
                          ('bt_out',20),('both_out',True),('end',12),('begin',11.2)):
            self.assertRaises(AssertionError,verify,dict(row,**{key:value}))
