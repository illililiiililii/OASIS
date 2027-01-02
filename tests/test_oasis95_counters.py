import unittest
from contextlib import contextmanager
from oasis95_counters import Counters,MARKER,opt_in


class Observe(unittest.TestCase):
    def test_split_and_repeated_records(self):
        a=b'12 aa_audio_focus 1 6\r\n'
        for n in range(len(a)+1):
            c=Counters()
            rows=list(c.read(a[:n]))
            rows.extend(c.read(a+a))
            self.assertEqual(rows,[('aa_audio_focus',12,1,6)]*2)
            self.assertFalse(c.read(a+a))
            with self.assertRaises(ValueError):c.read(b'')

    def test_bounded_fields(self):
        s=(b'1 private 2 3\n4294967296 perf_ms_frames 1 0\n'
           b'0 decode_calls_ms 3 9999999999\n34 perf_ms_frames 5000 11\n')
        self.assertEqual(Counters().read(s),[('perf_ms_frames',34,5000,11)])

    def test_exit_and_cleanup_are_independent(self):
        c=Counters()
        first=b'1 projection_exit 10 0\r\n'
        self.assertEqual(c.read(first),[('projection_exit',1,10,0)])
        self.assertEqual(c.read(first+b'4 projection_cleanup 113 2\n'),[('projection_cleanup',4,113,2)])

    def test_overlay(self):
        class Volume:
            def __init__(self,d):self.d=d
            def exists(self,name):return name==MARKER and 110 in self.d
            isfile=exists
            def readbytes(self,name):return self.d[110]
            def writebytes(self,name,v):self.d[110]=v
        @contextmanager
        def mount(im,parts,d,k,write=False):
            self.assertEqual(k,2)
            if im and write:d[3]=b'changed'
            yield Volume(d)
        sectors={3:b'unchanged'}
        parts={2:{'lba':(101,210)}}
        out=opt_in(mount,False,parts,sectors)
        self.assertEqual(out[110],b'')
        for im,data in [(False,out),(True,sectors)]:
            with self.assertRaises(ValueError):opt_in(mount,im,parts,data)
        self.assertEqual(sectors,{3:b'unchanged'})
