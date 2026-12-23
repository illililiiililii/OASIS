import unittest
from types import SimpleNamespace
from time import sleep
from unittest.mock import patch
from oasis50_audio import Wire
from oasis60_pipe import Fragments, Lookahead, Timeout, UsbTransferError, UsbTransferPending


class Transport(unittest.TestCase):
    def queue(self,items,depth=3):
        def invoke(*a,**kw):
            if not items:
                sleep(.003)
                raise Timeout('idle')
            item=items.pop(0)
            if isinstance(item,Exception):
                raise item
            return item
        p=SimpleNamespace(read_bulk_packet=lambda *a:b'original',version_packet=b'x',
                          bulk_input=None,reset=lambda:None,record_bulk=lambda *a:None,
                          backend=SimpleNamespace(invoke=invoke))
        q=Lookahead(p,depth)
        self.addCleanup(q.stop)
        self.link=SimpleNamespace(device=SimpleNamespace(read=None))
        return q

    def get(self,q):
        for i in range(100):
            try:
                return q.read(self.link,129,512)
            except UsbTransferPending:
                sleep(.001)
        self.fail('blocked')

    def test_packets(self):
        packets=[bytes([i])*n for i,n in enumerate([512,0,3,511,512,40]*15)]
        q=self.queue([Timeout('test'),*packets])
        self.assertEqual([self.get(q) for _ in packets],packets)
        self.assertLessEqual(q.metrics['peak'],3)
        self.assertGreater(q.metrics['timeouts'],0)
        with self.assertRaises(UsbTransferError):
            q.read(self.link,130,512)
        q.phone.reset()
        self.assertIsNone(q.worker)

    def test_stop_full(self):
        q=self.queue([b'x']*10,1)
        self.get(q)
        with q.cv:
            self.assertTrue(q.cv.wait_for(lambda:len(q.q)==1,1))
        q.stop()
        self.assertFalse(q.q)
        self.assertEqual(q.metrics['pending_at_close'],1)

    def test_fail_order(self):
        q=self.queue([b'a',b'x'*513,b'b'])
        self.assertEqual(q.read(self.link,129,64),b'original')
        self.assertEqual(self.get(q),b'a')
        with self.assertRaises(UsbTransferError):
            self.get(q)
        q.worker.join(1)
        self.assertFalse(q.worker.is_alive())

    def test_short_in_is_not_a_request_for_the_next_packet(self):
        # HG short-IN symptom, exercised with GD virtual endpoint and IRQs.
        from gd13my_musb import HostMusb
        for n in (0,1,3,4,31,63,64,127,255,508,509,511):
            with self.subTest(length=n):
                fifo=[b'x'*n,b'y'*512]
                m=HostMusb(SimpleNamespace(read=lambda a,s:fifo.pop(0)))
                mem=bytearray(b'!'*1032)
                m.dma_memory=(lambda a,s:4<=a<=1028-s,None,
                              lambda a,b:mem.__setitem__(slice(a,a+len(b)),b))
                m.set_cable(True,high_speed=True)
                m.write(0x114,2,512)
                m.write(0x11c,1,0x21)
                m.write(0x208,4,4)
                m.write(0x20c,4,1024)
                m.write(0x204,4,0x61d)
                m.write(0x116,2,0xc020)
                self.assertEqual(m.read(0x118,2),n)
                self.assertEqual(m.read(0x116,2)&0x4021,1)
                self.assertTrue(m.read(4,2)&2)
                self.assertEqual(m.read(0x20c,4),1024)
                m.write(0x204,4,0)
                m.write(0x20c,4,n)
                m.write(0x204,4,0x619)
                self.assertEqual(m.read(0x200,1),1)
                self.assertEqual(mem,b'!'*4+b'x'*n+b'!'*(1028-n))
                self.assertEqual(fifo,[b'y'*512])

    def test_resume(self):
        rx=Wire()
        f=Fragments()
        rx.header_observer=f.header
        with patch('oasis60_pipe.monotonic_ns',side_effect=[0,100000,150000]):
            for ch,flag in [(3,9),(4,11),(3,10),(3,11)]:
                for n in bytes([ch,flag,0,1])+bytes(5 if flag==9 else 1):
                    rx.feed(bytes([n]))
        self.assertEqual(f.metrics,dict(n=3,us=100,was_open=1,first=0,last=1,gap_header=2))
        self.assertEqual(rx.counts[3],2)
        self.assertFalse(rx.open_channels)
        f.header(3,10)
        self.assertEqual(f.metrics['invalid'],1)


class Retirement(unittest.TestCase):
    def test_visible_is_not_release(self):
        from oasis58_review import retirement60
        events = [dict(event='start58', decoder='dsp'),
                  dict(event='ack', seq=1, submit=1, reply=2, irq_ack=3, retired=4,
                       ticks=5, size=1, consumed=1, missing=0, fenced=True,
                       lcd=dict(visible=True, plane_sha256='a'), packed_sha256='a'),
                  dict(event='end', received=2, acknowledged=2, released=True,
                       pictures=2, retired=2)]
        self.assertEqual(retirement60(events), dict(receipts=1,visible=1,errors=[],balanced=True))
        for delta in (dict(retired=2),dict(missing=1),dict(fenced=False),
                      dict(packed_sha256='b'),dict(consumed=0)):
            self.assertTrue(retirement60([events[0],events[1]|delta,events[2]])['errors'])
        self.assertFalse(retirement60(events[:-1])['balanced'])
        events[-1]['retired']=1
        self.assertFalse(retirement60(events)['balanced'])


class Station(unittest.TestCase):
    def test_dsp_inventory_includes_fill_and_nonvisible(self):
        from oasis58_review import pictures61
        rows = [dict(event='start58',decoder='dsp',base=0),
                dict(event='ack',seq=2,pictures=2,retry=True,lcd=dict(visible=True)),
                dict(event='held-transition',seq=3,pictures=3),
                dict(event='no-target61',seq=4,pictures=4,matches_start=True),
                dict(event='end',pictures=4,retired=4)]
        self.assertEqual(pictures61(rows), dict(visible=1, fills=1, transitions=1, hidden=1,
                                                unknown=0, seen=4, errors=[]))
        rows[3]['matches_start']=False
        self.assertEqual(pictures61(rows)['unknown'],1)
        del rows[2]
        self.assertEqual(pictures61(rows)['errors'],['sequence','inventory'])

    def test_stop_ledger_is_separate_from_display_inventory(self):
        from oasis58_review import pictures61
        start = dict(event='start58', decoder='dsp', stream=1, base=0)
        stop = dict(event='stop-retired72', epoch=1, pictures=1, seq=1,
                    submit=1, reply=2, irq=3, released_at=4, ticks=5)
        end = dict(event='end', pictures=1, retired=1)
        r = pictures61([start, stop, end])
        self.assertEqual((r['stopped'],r['visible'],r['errors']), (1,0,[]))
        for change in (dict(epoch=2), dict(irq=5), dict(released_at=None), dict(seq=3)):
            self.assertTrue(pictures61([start, stop|change, end])['errors'])
        self.assertTrue(pictures61([start, stop, stop|dict(seq=2,pictures=2), end])['errors'])
        self.assertTrue(pictures61([start, end])['errors'])

    def test_abort_is_not_shutdown(self):
        from oasis58_review import anomalies61
        one = dict(event='ack',lcd={'visible':True})
        end = dict(event='end', reason='authenticated local exit')
        self.assertEqual(anomalies61([one,end]),[])
        self.assertIn('termination', anomalies61([one,end|dict(reason='unverified DSP or scanout')]))
        self.assertIn('scanout', anomalies61([one,dict(event='unverified-primary61'),end]))
        self.assertIn('interruption', anomalies61([one,dict(event='clear',numbers=1),end]))

    def test_post_failure_trace_is_retired_bounded_and_never_visible(self):
        from types import SimpleNamespace as N
        from unittest.mock import patch, Mock
        from oasis58_live import Fusion
        picture = dict(seq=2, submit=1,reply=2,irq_ack=3,released=4,fenced=True,
                       size=1,consumed=1,status=0,missing=0,outside=0)
        def run(**extra):
            return N(args=N(trace_primary61=True),authenticated=True,observed=1,
                     unresolved57=0,options=N(pictures=[{},picture|extra]),clock_ticks=lambda:5,
                     previous_ack_tick=0,stream_base=0,acks=1,verified=1,record=Mock(),
                     phase57='rear',starts=1,uart=N(output=b''))
        with patch('oasis58_live.screen',return_value=dict(visible=False,overlays=0,lcd_rgb='x')) as lcd:
            for err in (dict(irq_ack=5),dict(fenced=False),dict(outside=1),dict(seq=1),
                        dict(status=1),dict(missing=1),dict(consumed=0)):
                self.assertFalse(Fusion.trace_primary61(run(**err)))
            trial=run()
            self.assertTrue(Fusion.trace_primary61(trial))
            self.assertEqual((trial.verified,trial.observed,trial.unresolved57),(1,2,1))
            self.assertEqual(trial.record.call_args.args,('unverified-primary61',))
            trial=run()
            trial.unresolved57=4
            self.assertFalse(Fusion.trace_primary61(trial))
            trial.notarget61=True
            self.assertFalse(Fusion.trace_primary61(trial))
            trial.primary_epoch61=1
            trial.primary61='x'
            self.assertTrue(Fusion.trace_primary61(trial))
            self.assertEqual((trial.verified,trial.observed,trial.unresolved57),(1,2,4))
            self.assertEqual(trial.record.call_args.args,('no-target61',))
            lcd.return_value['overlays']=1
            self.assertFalse(Fusion.trace_primary61(run()))

    def test_lcd_regions(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from PIL import Image
        from oasis60_station import compare
        with TemporaryDirectory() as tmp:
            a, b = Path(tmp)/'a.png', Path(tmp)/'b.png'
            img = Image.new('RGB',(800,480))
            img.save(a)
            img.putpixel((400,60), (0,0,1))
            img.putpixel((799,479), (1,0,0))
            img.save(b)
            self.assertEqual(compare(a,b),dict(header=0,map=0,panel=1,shortcuts=1))
            Image.new('RGB',(480,800)).save(b)
            with self.assertRaises(ValueError):
                compare(a,b)
