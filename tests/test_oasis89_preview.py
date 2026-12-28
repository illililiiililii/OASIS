"""Same tap checks, visible files and byte counts with a fixed viewer buffer."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from types import SimpleNamespace
import re
from PIL import Image
from oasis89_preview import Preview,TailPreview,STAGES,MARKS
from oasis54_home import Home


class Check(TestCase):
    def test_uart(self):
        p=Preview()
        raw=bytearray()
        def check():
            a,b,c=p.observe(raw)
            self.assertEqual(a,tuple(raw.count(b) for b in
                (b'I30_HOME enter',b'I30_HOME leave',b'I30_HOME stock display preemption',
                 b'I30_HOME release failed',b'FAULT:')))
            self.assertEqual(b,tuple(raw.count(b'O55 '+k) for k in
                (b'down',b'up',b'request',b'opened',b'cancelled',b'no owner',b'priority')))
            self.assertEqual(c,re.findall(rb'O54 D[0-9]{4} B[0-9]{4}',raw))
        for value in (b'I30_HOME enterO55 downO55 upO54 D0007 B0012I30_HOME stock display preemption'
                      b'I30_HOME release failedFAULT:I30_HOME leaveO55 cancelledO55 priority'):
            raw.append(value)
            check()
            check()
        self.assertEqual(p.uart_hits,len(raw))
        raw[-1]^=1
        check()
        raw.clear()
        check()

    def test_tail_every_join(self):
        for token in (*STAGES,*MARKS,b'O54 D0000 B1234'):
            for split in range(len(token)+1):
                with self.subTest(token=token,split=split):
                    ref,p=Preview(),TailPreview()
                    raw=bytearray(token+token[:split])
                    self.assertEqual(p.observe(raw),ref.observe(raw))
                    raw.extend(token[split:]+token)
                    self.assertEqual(p.observe(raw),ref.observe(raw))
                    self.assertEqual(p.appends,1)
                    self.assertEqual(p.observe(raw),ref.observe(raw))
                    self.assertEqual(p.uart_hits,1)
                    raw[0]=0
                    raw.extend(token)
                    self.assertEqual(p.observe(raw),ref.observe(raw))
                    self.assertEqual(p.appends,1)

    def test_tail_nonappend_fallback(self):
        from random import Random
        rng=Random(89)
        ref,p=Preview(),TailPreview()
        raw=bytearray()
        for _ in range(500):
            op=rng.randrange(9)
            if op==0:del raw[:rng.randrange(len(raw)+1)]
            if op==1 and raw:raw[rng.randrange(len(raw))]^=0x80
            if op>2:
                raw.extend(rng.choice((*MARKS,*STAGES,b'O54 D0000 B0000',b'O54 D000X B0001',b'\0')))
            self.assertEqual(p.observe(raw),ref.observe(raw))
        self.assertEqual(p.uart_total,ref.uart_total)
        self.assertEqual(p.uart_hits,ref.uart_hits)
        self.assertEqual(p.report()['snapshot_bytes'],len(raw))

    def test_same_rgb_and_status(self):
        preview=Preview()
        pixels=bytearray(800*480*3)
        shown=[]
        def read(*_):
            shown.append(True)
            return {},pixels
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            g=SimpleNamespace(display=SimpleNamespace(capture_rgb=read),output=folder/'status',
                              cpu=SimpleNamespace(mem_read=None),contains_ram=None)
            for i in (-1,-1,0,-1,600,600):
                if i>=0:
                    pixels[i]^=1
                g.preview89=None
                Home.save(g,'reference')
                g.preview89=preview
                Home.save(g,'lcd')
                f=folder/'lcd.png'
                self.assertEqual(f.read_bytes(),(folder/'reference.png').read_bytes())
                with Image.open(f) as im:
                    self.assertEqual(im.tobytes(),bytes(pixels))
            self.assertEqual(preview.report()['png'],[2,6])
            self.assertEqual(len(shown),12)
