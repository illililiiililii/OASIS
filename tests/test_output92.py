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

    def test_simultaneous_timeline_and_independent_outputs(self):
        from oasis92_levels import timeline,path_detail,hint
        samples=[(1,0,0),(0,1,0),(0,0,1),(1,1,1),(1,0,1)]*4
        result=signals(samples)
        self.assertEqual(timeline(samples),(1,2,4,7,5)*4)
        self.assertEqual(path_detail(result,0),'출력과 동시 8회   수신만 4회')
        self.assertEqual(path_detail(result,1),'출력과 동시 4회   수신만 4회')
        self.assertEqual(path_detail(result,2),'입력과 동시 8회   출력만 4회')
        self.assertIn('믹서',hint(result))
        self.assertEqual(timeline([(FLOOR,FLOOR,FLOOR)]*20),(0,)*20)
        self.assertRaises(ValueError,timeline,samples[:-1])
        self.assertEqual(path_detail(None,2),'—')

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

    def test_observer_epoch_guard(self):
        from unittest.mock import Mock, patch
        from oasis92_levels import Window
        w=Window(object(),object())
        meters=[Mock() for _ in range(3)]
        for i,meter in enumerate(meters):
            meter.GetPeakValue.return_value=(.25,0,.20)[i]
        for ended,delta,good in (('first',1.2,True),('second',1.2,False),('first',.1,False),('first',3.1,False)):
            with patch('oasis92_levels.open_meters',return_value=('first',meters)), \
                    patch('oasis92_levels.current',return_value=(ended,None,None)), \
                    patch('oasis92_levels.monotonic',side_effect=(1,1+delta)):
                for _ in range(19):
                    self.assertIsNone(w.poll())
                if good:
                    self.assertEqual(w.poll(),dict(bt=20,ce=0,device=20,bt_out=20,ce_out=0,both_out=0))
                    self.assertEqual(w.trace,(5,)*20)
                else:
                    self.assertRaises(ValueError,w.poll)
                    self.assertEqual(w.trace,())
                self.assertEqual(w.samples,[])
                self.assertIsNone(w.meters)
        meters[0].GetPeakValue.side_effect=OSError('gone')
        with patch('oasis92_levels.open_meters',return_value=('first',meters)):
            self.assertRaises(OSError,w.poll)
            self.assertIsNone(w.key)
            self.assertIsNone(w.meters)

    def test_owner_and_child(self):
        from unittest.mock import Mock, patch
        import sys
        from oasis92_levels import locate,ROOT
        owner,receiver=Mock(pid=10),Mock()
        owner.name.return_value='pythonw.exe'
        owner.cwd.return_value=ROOT.parent
        owner.cmdline.return_value=['pythonw','tools/oasis90_drive.py','bt-rows']
        owner.children.return_value=[receiver]
        receiver.name.return_value='powershell.exe'
        cmd=['-File',str(ROOT/'oasis63_receiver.ps1'),'-Open','-DesktopOwner','10','-DesktopInput']
        lib=Mock()
        lib.Error=ValueError
        lib.Process.return_value=owner
        with patch.dict(sys.modules,psutil=lib):
            for tail in ([],['-GuardedRepair']):
                receiver.cmdline.return_value=cmd+tail
                self.assertEqual(locate(10),(owner,receiver))
            for invalid in (cmd[:-1],cmd+['another'],cmd[:4]+['11',cmd[-1]],['-Other',*cmd[1:]]):
                receiver.cmdline.return_value=invalid
                self.assertRaises(ValueError,locate,10)
            receiver.cmdline.return_value=cmd
            lib.process_iter.return_value=[owner,owner]
            self.assertRaises(ValueError,locate)
            owner.cmdline.return_value[-1]='live'
            self.assertRaises(ValueError,locate,10)

    def test_caption_requires_paired_evidence(self):
        from oasis92_levels import hint
        samples=[(1,0,0),(0,0,1)]*10
        self.assertIn('믹서',hint(signals(samples)))
        self.assertIn('BT와 기본',hint(signals([(1,0,1)]*2)))
        self.assertIn('가상 CE와 기본',hint(signals([(0,1,1)]*2)))
        self.assertIn('BT와 가상 CE',hint(signals([(1,1,1)]*2)))
        self.assertIn('재생 상태',hint(signals([(0,0,0)]*20)))
        self.assertIn('확인되지',hint(signals([(0,0,1)]*20)))

    def test_open_status_has_no_device_data(self):
        from oasis90_fast import bt_open_status
        for word,kind in ((b'Success','accepted'),(b'RequestTimedOut','timeout'),(b'DeniedBySystem','denied'),
                          (b'UnknownFailure','failed'),(b'unrecognized','failed')):
            self.assertEqual(bt_open_status(b'open '+word+b' state Closed\r\n'),kind)
        for other in (b'open',b'open Success',b'open foo value bar',b'open name with space state Closed',
                      b'other x state y',b'receiver Opened 0'):
            self.assertIsNone(bt_open_status(other))
