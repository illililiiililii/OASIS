"""Offline split/combined transport controls for the OASIS timing observer."""
import unittest
import struct
from ingress17 import Meter,observe

def frame(flags,size,channel=3):
    extra=4 if flags&3==1 else 0
    return struct.pack('>BBH',channel,flags,size)+b'x'*(extra+size)

class MeterTest(unittest.TestCase):
    def test_splits(self):
        raw=frame(3,8)+frame(11,6,4)+frame(9,2)+frame(8,8)+frame(10,7)+frame(11,19)
        for width in range(1,len(raw)+1):
            m=Meter()
            seen=[]
            for i in range(0,len(raw),width):
                m.feed(raw[i:i+width],float(i),seen.append)
                self.assertLess(len(m.header),4)
            self.assertEqual([s.split()[4:] for s in seen],[['9','2'],['8','8'],['10','7'],['11','19']])
            self.assertFalse(m.remaining or m.header or m.bad)

    def test_invalid(self):
        for invalid in [frame(11,0),frame(0x80,4)]:
            m=Meter()
            seen=[]
            m.feed(invalid+frame(11,7),1.,seen.append)
            self.assertEqual(seen,['OASIS17 invalid'])

    def test_session_boundary(self):
        class Port:
            def read(self,addr,data): return data
            def write(self,addr,data): return 17
            def close_device(self,*,keep_link=False): return keep_link
        observe(Port,b'version')
        port=Port()
        seen=[]
        port.trace=seen.append
        raw=frame(11,22)
        self.assertIs(port.read(1,raw),raw)
        self.assertEqual(port.write(2,b'version'),17)
        port.read(1,raw[:2])
        self.assertTrue(port.close_device(keep_link=True))
        port.read(1,raw[2:])
        port.close_device()
        port.read(1,raw)
        self.assertEqual(len(seen),1)
        self.assertNotIn('x',seen[0])
