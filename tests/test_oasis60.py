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
        self.assertEqual(f.metrics,dict(n=3,us=100,was_open=1,first=0,last=1))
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
