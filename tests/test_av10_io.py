import tempfile
import unittest
from av10_io import inject, ReadOnlyHsMmc


class Bench:
    step = 1
    ticks = 0
    dma = None

    def __init__(self, f):
        self.card = ReadOnlyHsMmc(f,first_lba=100)
        self.card.state = 4
        self.events = []

    def clock_ticks(self):
        return self.ticks

    def record(self, kind, **_):
        self.events.append(kind)

    def poll_devices(self, cpu):
        pass


class TestProbe(unittest.TestCase):
    def test_read(self):
        for mode in ('delay','control','short','reset'):
            with self.subTest(mode=mode), tempfile.TemporaryFile() as f:
                f.write(bytes(512)+b'v'*1024)
                f.flush()
                b = inject(Bench,101,'delay' if mode=='reset' else mode)(f)
                c = b.card
                c.write(0x104,4,512|(2<<16))
                c.write(0x108,4,101)
                issue = lambda: c.write(0x10c,4,(18<<24)|(1<<21))
                issue()
                if mode=='short':
                    self.assertEqual(c.read(0x130,4)&(c.DTO|c.ERRI),c.DTO|c.ERRI)
                    self.assertFalse(c.payload)
                    c.write(0x130,4,0xffffffff)
                    issue()
                    self.assertIn('retry',b.events)
                elif mode in ('reset','delay'):
                    self.assertFalse(c.payload)
                    b.ticks=16383
                    b.poll_devices(None)
                    self.assertFalse(c.payload)
                    if mode=='reset':
                        c.write(0x10,4,2)
                    b.ticks=16384
                    b.poll_devices(None)
                    if mode=='reset':
                        self.assertIn('cancelled',b.events)
                        self.assertFalse(c.payload)
                        continue
                self.assertEqual(c.payload,b'v'*1024)
                self.assertFalse(c.overlay)
                self.assertEqual(b.events.count('rb-read'),1)
