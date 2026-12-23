"""OASIS 59 PC evidence and transport regression tests."""
from types import SimpleNamespace
import unittest
from hashlib import sha256
from oasis58_source import PLAN, Direct59
from oasis59_dispatch import pair
from oasis59_flow import follow
from oasis59_product import body
from oasis50_audio import Wire


class TestCombined(unittest.TestCase):
    def test_full_sequence(self):
        ops=[op for tick,op in Direct59.plan]
        self.assertEqual(ops[7:11],['probe-ipod58','rear','clear','menu'])
        self.assertEqual(ops[:8]+ops[10:],[op for tick,op in PLAN])
        self.assertEqual(ops.count('rear'),3)
        self.assertEqual(ops.count('clear'),3)
        self.assertEqual(sorted(Direct59.plan),list(Direct59.plan))

    def test_dispatch_is_not_fifo_across_windows(self):
        def event(owner,sp,t,done=False):
            return dict(owner=owner,sp=sp,ticks=t,pc='0x1bc9c' if done else '0x1bc98')
        a,b,c=event(1,3,7),event(2,3,8),event(1,7,9)
        self.assertEqual(pair([a,b,c,event(1,7,14,True),event(2,3,19,True)]),
                         ([(c,5),(b,11)],[a]))

    def test_unattended_requires_no_control_inputs(self):
        from oasis58_review import operator_actions
        self.assertEqual(operator_actions(['operator screen 172', 'operator screen 196']),0)
        self.assertEqual(operator_actions(['operator tap 171', 'operator nav 211', 'operator new 242']),3)

    def test_music_windows_include_late_stop_and_restarts(self):
        from oasis58_review import music_intervals59
        rows=[[0,0,1,3,0x8001,0,0,0,0,0],[5,50,1,4,0x8001,0,1,1,0,0],
              [60,90,1,4,0x8002,0,2,8,1,6],[65,120,1,4,0x8001,0,4,10,3,7],
              [85,130,1,3,0,0,5,11,4,8]]
        self.assertEqual(music_intervals59([]),[])
        self.assertEqual([(s['phase'],s['ms'],s['video'],s['music']) for s in music_intervals59(rows)],
                         [('before',5,0,0),('start',55,1,6),('stop',5,2,1),('start',20,1,1)])

    def test_longest_video_gap_excludes_decoders_restarting(self):
        from oasis58_review import longest_video59
        def e(t,kind=1,ch=3,code=0):
            return [t,t*10,kind,ch,code,20,t,0,t,t]
        rows=[e(2,code=0x8001),e(3),e(4,2,3,0x8004),e(6,1,4,0x8002),e(8),e(10,code=0x8002)]
        self.assertIsNone(longest_video59(rows[:4]))
        best=longest_video59(rows+[e(60,code=0x8001),e(70),e(71)])
        self.assertEqual((best['ms'],best['last_ack_ms'],best['since_music_stop_ms']),(5,1,2))

    def test_censor(self):
        from oasis58_review import inputs59
        touch=[100,1,7,1,3,0,10,0,2,0]
        music=[640,3,1,4,0,0,10,2,2,2]
        video=[840,5,1,3,0,0,11,2,3,2]
        rows=inputs59([touch,music,video],[],['operator radio 4'])
        self.assertFalse(rows[0]['data'])
        self.assertEqual(rows[0]['music'],2)
        self.assertEqual(rows[0]['observed_ms'],540)
        self.assertTrue(inputs59([touch,music,video],[],[])[0]['data'])

    def test_goodbye_requires_local_request_and_ordered_release(self):
        from oasis58_live import local_exit59, AUTH
        from oasis_live_phone import RELEASE
        req=b'OASIS local GOODBYE sent.'
        ack=b'OASIS authenticated GOODBYE reply.'
        stats={'exit_service':1}
        from oasis58_live import v
        ui,listener=v.MANUAL_DESTROYED,v.LISTENER_STOPPED
        self.assertTrue(local_exit59(AUTH+req+ui+ack+listener,stats))
        self.assertTrue(local_exit59(AUTH+req+ack+listener+ui,stats))
        for seq in (AUTH+req+ui+listener, AUTH+ack+req+ui+listener, AUTH+req+ack+RELEASE,
                    AUTH+req+ack+ui+listener+RELEASE, AUTH+req+ack+ui, AUTH+req+ack+listener,
                    AUTH+req+ack+ui+listener+listener):
            self.assertFalse(local_exit59(seq,stats))
        self.assertFalse(local_exit59(AUTH+req+ack+listener+ui,{}))

    def test_dmb_evidence(self):
        from oasis58_review import primary_only
        layers=dict(event='layers',ticks=7,pictures=3,primary='a',lcd='a')
        sample=dict(event='source-sample',ticks=7,pictures=3,sha256='a')
        frame=dict(event='unverified-transition',owner='dmb',ticks=7,pictures=3,planes=0,seq=1)
        self.assertTrue(primary_only([layers,sample,frame])[0]['primary_only'])
        self.assertFalse(primary_only([layers,dict(sample,sha256='b'),frame])[0]['primary_only'])
        self.assertFalse(primary_only([layers,dict(frame,planes=1)])[0]['primary_only'])

    def test_both_exact_paints_and_no_corner_mask(self):
        from PIL import Image
        from pathlib import Path
        from oasis59_product import dmb
        base=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration'
        images=[]
        for name in ('oasis58/dmb.png','oasis59/dmb-repaint.png'):
            with Image.open(base/name) as f:
                images.append(bytearray(f.tobytes()))
            self.assertTrue(dmb(images[-1]))
            self.assertFalse(dmb(images[-1][1:]))
        a,b=images
        pos=[i for i in range(192000,len(a),3) if a[i:i+3]!=b[i:i+3]]
        self.assertEqual(len(pos),48)
        i=pos[0]
        a[i:i+3]=b[i:i+3]
        self.assertFalse(dmb(a))

    def test_body(self):
        rgb=bytes(1152000)
        digest=sha256(rgb[-960000:]).hexdigest()
        self.assertTrue(body(b'x'+rgb[1:],digest))
        self.assertFalse(body(rgb[:-1]+b'x',digest))
        self.assertFalse(body(rgb[1:],digest))

    def test_body_tail_is_not_a_missing_fragment(self):
        for flags,expected in ((11,0),(9,1)):
            rx,tx=Wire(),Wire()
            p=SimpleNamespace(backend=SimpleNamespace(invoke=lambda fn,d:fn(d)))
            def read(data):
                rx.feed(data)
            c=follow(p,rx,tx,iter(range(0,10000000,1000000)).__next__)
            p.backend.invoke(read,bytes((3,flags,0,3,1)))
            p.backend.invoke(read,bytes(2 if flags==11 else 6))
            p.backend.invoke(read,bytes((3,11 if flags==11 else 10,0,1,0)))
            self.assertEqual((c['gap_started_open'],c['gap_tail_bytes']),(expected,0 if expected else 2))

    def test_split_audio_boundaries(self):
        rx,tx=Wire(),Wire()
        p=SimpleNamespace(backend=SimpleNamespace(invoke=lambda fn,d:fn(d)))
        def read(data):
            rx.feed(data)
        c=follow(p,rx,tx,iter(range(0,10000000,1000000)).__next__)
        for packet in (bytes((3,11,0,1,4)),bytes((4,11,0,7,1)),bytes(3),bytes(3),bytes((3,11,0,1,8))):
            p.backend.invoke(read,packet)
        self.assertEqual([c['gap_'+name+'_count'] for name in ('within_music','after_music','other','retry')],
                         [2,1,1,0])
        self.assertEqual(c['gap_within_music_ns'],2000000)
        self.assertEqual(c['gap_after_music_ns'],1000000)
        from oasis59_flow import gap_summary
        h = dict(gap_header=2,was_open=0,first=1,last=1)
        summary = gap_summary(c,h)
        self.assertEqual(summary['resume'],'new')
        self.assertEqual(summary['outside_mean_ms'],dict(within_music=1,after_music=1,other=1))
        for change in (dict(gap_header=3),dict(was_open=1),dict(invalid=1),dict(first=0)):
            self.assertEqual(gap_summary(c,{**h,**change})['resume'],'unknown')
        c['gap_started_open']=1
        h.update(was_open=1,first=0,last=0)
        self.assertEqual(gap_summary(c,h)['resume'],'continuation')
        c['gap_previous_header']=0
        self.assertEqual(gap_summary(c,h)['resume'],'unknown')

    def test_timing(self):
        rx,tx=Wire(),Wire()
        def read(data):
            rx.feed(data)
            return data
        def write(data):
            tx.feed(data)
            return len(data)
        def invoke(fn,*args):
            return fn(*args)
        clock=iter(range(0,20000000,1000000))
        p=SimpleNamespace(backend=SimpleNamespace(invoke=invoke))
        c=follow(p,rx,tx,lambda:next(clock))
        def call(fn,ch):
            data=bytes((ch,11,0,1,99))
            self.assertEqual(p.backend.invoke(fn,data),data if fn is read else len(data))
        call(read,3)
        call(write,3)
        call(read,4)
        call(read,3)
        self.assertEqual((c['gap_us'],c['music_in_gap'],c['in_calls'],c['since_video_out_us']),
                         (6000,1,2,4000))
        self.assertEqual((c['gap_outside_ns'],c['gap_in_ns'],c['gap_video_out']),
                         (4000000,2000000,1))
        success=read
        def read(_):
            raise TimeoutError()
        with self.assertRaises(TimeoutError):
            p.backend.invoke(read,None)
        self.assertEqual(c['read_exception'],1)
        read=success
        # One failed request between successful video reads is not host idle.
        call(read,3)
        self.assertEqual(c['gap_us'],6000)  # retain the widest completed interval
        clock=iter(range(20000000,50000000,1000000))
        call(read,3)
        def read(_):
            raise TimeoutError()
        for _ in range(6):
            with self.assertRaises(TimeoutError):
                p.backend.invoke(read,None)
        read=success
        call(read,3)
        self.assertEqual((c['gap_us'],c['gap_failures'],c['gap_failed_ns'],c['gap_outside_ns'],
                          c['gap_longest_ns'],c['gap_in_ns']),(14000,6,6000000,7000000,1000000,1000000))

        self.assertEqual((c['gap_retry_count'],c['gap_retry_ns'],c['gap_other_count']),(6,6000000,1))
        self.assertEqual(sum(c['gap_'+kind+'_ns'] for kind in
                             ('within_music','after_music','other','retry')),c['gap_outside_ns'])
