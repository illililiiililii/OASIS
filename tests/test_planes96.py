"""PC transfer tests including a fault in the second plane, before publication."""
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import patch

from planes96 import Planes,Planar,OUTPUT
from host92_video import VideoDevice
from test_host92 import ARENA,DATA,INPUT,PLANES,packets
import test_lifetime95


class Plane(bytearray):
    def __init__(self,w,h,pad,ch):
        self.width,self.height,self.line_size=w,h,w+pad
        super().__init__((bytes([ch])*w+b'X'*pad)*h)


@unittest.skipUnless(sys.platform=='win32','MF transfer on Windows')
class Transfer(unittest.TestCase):
    def test_padding_bounds_and_publication(self):
        p=Planes()
        frame=SimpleNamespace(planes=[Plane(800,480,0,1),Plane(400,240,48,2),Plane(400,240,3696,3)])
        held=p._pack(frame)
        self.assertEqual(held,Planar._pack(p,frame))
        self.assertEqual(held,b'\x01'*384000+b'\x02'*96000+b'\x03'*96000)
        frame.planes[0][2]=8
        self.assertEqual(p._pack(frame)[2],8)
        self.assertEqual(held[2],1)
        del frame.planes[2][-1]
        with patch.object(p,'copy') as copy:
            self.assertRaises(ValueError,p._pack,frame)
            self.assertFalse(copy.called)
        p.discard()


@unittest.skipUnless(sys.platform=='win32','MF transfer on Windows')
class Device(test_lifetime95.Lifetime):
    def setUp(self):
        super().setUp()
        self.host=VideoDevice(self.guest,self.fixture,color=True,packed=True,plane_trial=True)

    def test_constructor_does_not_commit_lease_on_error(self):
        with patch('planes96.system_copy',side_effect=OSError('missing system DLL')):
            self.assertRaisesRegex(OSError,'missing system DLL',self.call,'decoder_open')
        self.assertIsNone(self.host.owner)
        self.assertIsNone(self.host.codec)
        self.assertEqual(self.host.opens,0)
        self.host.dispose()

    def test_second_plane_fault_before_publish(self):
        old=self.start()
        cpu=self.cpu
        data=next(iter(packets(31,30,3)))
        cpu.mem_write(DATA,data)
        mark=b'\xaf'*OUTPUT
        cpu.mem_write(ARENA+INPUT,mark)
        original=old.copy
        def fail(dst,w,src,pitch,cols,rows):
            if cols==400:
                return -1
            return original(dst,w,src,pitch,cols,rows)
        with patch.object(old,'copy',side_effect=fail) as copy:
            self.assertNotEqual(self.call('decoder_step',DATA,len(data),PLANES),0)
            self.assertEqual(copy.call_count,2)
        self.assertTrue(old.failed)
        self.assertEqual((old.frames,self.host.decoded,self.host.rejected),(0,0,1))
        self.assertEqual(cpu.mem_read(ARENA+INPUT,OUTPUT),mark)
        self.assertEqual(self.call('decoder_close'),0)
        self.assertIsNone(old.codec)
        self.start()
        self.submit()
        self.assertEqual(self.call('decoder_close'),0)
        self.host.dispose()
