"""Counterexamples for a pre-key motion measurement. No CE instance."""
import unittest
from check_a011_motion import timeline,R4,R6


class Samples(unittest.TestCase):
    def test_resume_failure_distinguishes_keyframe_from_lcd(self):
        from types import SimpleNamespace
        from check89_navikey import resume_failure
        peer=SimpleNamespace(timing=[{}]*30+[{'keyframe':False}],
                             surfaces=[{'ok':False}]*30+[{'ok':True}]*12)
        self.assertEqual(resume_failure(peer),dict(first_resume_keyframe=False,failed_scans=[]))
        peer.timing[30]['keyframe']=True
        peer.surfaces[31]=dict(ok=False,n=32,x=341,tick=42,extra='ignore')
        self.assertEqual(resume_failure(peer),dict(first_resume_keyframe=True,
                         failed_scans=[dict(n=32,x=341,tick=42)]))

    def test_failed_scan_must_match_retained_bytes_and_never_replace(self):
        from check89_navikey import save_failed_scan,HEADER
        from tempfile import TemporaryDirectory
        from hashlib import sha256
        from pathlib import Path
        raw=HEADER+bytes(800*480*3)
        with TemporaryDirectory() as temp:
            folder=Path(temp).resolve()
            row=dict(n=31,sha256=sha256(raw).hexdigest())
            for n,data in ((30,raw),(32,raw),(31,raw[:-1]),(31,raw[:-1]+b'x')):
                with self.assertRaises(ValueError):save_failed_scan(folder,(n,data),row)
            self.assertEqual(list(folder.iterdir()),[])
            name=save_failed_scan(folder,(31,raw),row)
            self.assertEqual((folder/name).read_bytes(),raw)
            with self.assertRaises(FileExistsError):save_failed_scan(folder,(31,raw),row)

    def setUp(self):
        self.clock=dict(tick_hz=32768,terminal_time_error=False)
        self.ref=[(str(k),str(k+100)) for k in range(30)]
        ledger=[]
        for ch,n in ((3,30),(4,66),(6,12)):
            for i in range(n):
                t=i*(100 if ch==3 else 8)
                ledger.extend([[t,'tx',ch,0],[t+70,'rx',ch,0x8004]])
        self.r=dict(tls=True,media=True,video=30,guide=12,audio_sent=66,ledger=sorted(ledger),
                    capture=dict(source='dma'),
                    navi=dict(events=[dict(name='before',tick=3000,video=30,parks=0,returns=0)]),
                    ack=[dict(guest_ticks=70,h264_sha256=a) for a,b in self.ref],
                    surfaces=[dict(ok=True,n=i+1,tick=i*100+70,x=i*11,sha256=b)
                              for i,(a,b) in enumerate(self.ref)])

    def check(self):
        return timeline(R4,'2114',self.ref,self.r,self.clock,'fixture')

    def test_scope(self):
        v=self.check()
        self.assertIsNone(v['whole_session_pass'])
        self.assertEqual(v['observed_fps'],327.68)
        with self.assertRaises(ValueError):
            timeline(R6,'2114',self.ref,self.r,self.clock,'fixture')

    def add_return(self):
        self.r['navi']['events']+=[dict(name='granted',tick=8000,video=30,parks=1,returns=1),
                                  dict(name='back',tick=15000,video=42,parks=1,returns=1)]
        self.r['video']=42
        for i in range(30,42):
            t=8010+(i-30)*500
            self.r['ledger']+=[[t,'tx',3,0],[t+400,'rx',3,0x8004]]
            self.ref.append((str(i),str(i+100)))
            self.r['ack'].append(dict(guest_ticks=400,h264_sha256=str(i),keyframe=i==30))
            self.r['surfaces'].append(dict(ok=True,n=i+1,tick=t+400,x=i*11,sha256=str(i+100)))

    def test_first_music_trial_requires_separate_receipt_and_full_return(self):
        from check_a011_motion import R12,R13,DRAINED,MIX
        self.add_return()
        self.r.update(goodbye=True,exit_seen=True)
        self.r['navi']['same_session']=True
        def run(version,tag):
            return timeline(version,tag,self.ref,self.r,self.clock,'fixture')
        self.assertEqual(run(DRAINED,'2204')['resume']['verified_frames'],12)
        self.assertEqual(run(MIX,'2214')['resume']['verified_frames'],12)
        self.assertEqual(run(R13,'2224')['resume']['verified_frames'],12)
        with self.assertRaises(ValueError):run(R13,'2194')
        with self.assertRaises(ValueError):run(R12,'2224')
        with self.assertRaises(ValueError):run(MIX,'2204')
        with self.assertRaises(ValueError):run(DRAINED,'2214')
        with self.assertRaises(ValueError):run(R12,'2204')
        with self.assertRaises(ValueError):run(DRAINED,'2194')
        self.r['goodbye']=False
        with self.assertRaises(ValueError):run(DRAINED,'2204')
        with self.assertRaises(ValueError):run(R13,'2224')

    def test_r12_tuner_needs_all_parked_transitions(self):
        from check_a011_motion import R12
        self.add_return()
        self.r.update(goodbye=True,exit_seen=True)
        self.r['navi']['same_session']=True
        names=['map','map-home','home-fm','opened','fm','dmb','fm-one','fm-nav','fm-map-home','home-aa']
        events=self.r['navi']['events']
        events[1:1]=[dict(name=n,tick=4000+i*100,video=30,parks=1,returns=0) for i,n in enumerate(names)]
        def measured(number='2195'):
            return timeline(R12,number,self.ref,self.r,self.clock,'fixture',tuner=True)
        result=measured()
        self.assertEqual(result['resume']['parked_ms'],152.588)
        self.assertEqual(result['resume']['home_aa_to_first_ms'],107.117)
        self.assertEqual(result['max_gap_ms'],3.052)
        with self.assertRaises(ValueError):measured('2194')
        with self.assertRaises(ValueError):measured('2185')
        events[6]['video']=31
        with self.assertRaises(AssertionError):measured()
        del events[6]
        with self.assertRaises(AssertionError):measured()

    def test_return_excludes_the_native_ui(self):
        self.add_return()
        v=self.check()
        self.assertEqual(v['max_gap_ms'],3.052)
        self.assertEqual(v['p95_age_ms'],2.136)
        self.assertEqual(v['resume']['grant_to_first_ms'],12.512)
        self.assertEqual(v['resume']['last_gap_ms'],15.259)
        self.r['navi']['events'][1]['tick']=8050
        with self.assertRaises(AssertionError):self.check()
        self.r['navi']['events'][1]['tick']=8000
        self.r['surfaces'][-1]['sha256']='123'
        with self.assertRaises(AssertionError):self.check()

    def test_r11_requires_late_frames_and_shutdown(self):
        from check_a011_motion import R11
        for changed in (dict(video=30),dict(navi=dict(same_session=False)),
                        dict(goodbye=False),dict(exit_seen=False)):
            row=dict(self.r,video=42,navi=dict(same_session=True),goodbye=True,exit_seen=True)
            row.update(changed)
            with self.assertRaisesRegex(ValueError,'incomplete R11'):
                timeline(R11,'2184',self.ref,row,self.clock,'example')

    def test_ack_is_not_an_image(self):
        for key,value in (('tick',17),('x',0),('sha256','100'),('ok',False),('n',1)):
            with self.subTest(key=key):
                old=self.r['surfaces'][1][key]
                self.r['surfaces'][1][key]=value
                with self.assertRaises(AssertionError):self.check()
                self.r['surfaces'][1][key]=old

    def test_no_wrong_clock_or_missing_guidance(self):
        self.clock['tick_hz']=1000
        with self.assertRaises(AssertionError):self.check()
        self.clock['tick_hz']=32768
        self.r['ledger'].remove([70,'rx',6,0x8004])
        with self.assertRaises(AssertionError):self.check()
