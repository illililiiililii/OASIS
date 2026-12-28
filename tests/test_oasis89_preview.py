"""Same tap checks, visible files and byte counts with a fixed viewer buffer."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from types import SimpleNamespace
import re
from PIL import Image
from oasis89_preview import Preview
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
