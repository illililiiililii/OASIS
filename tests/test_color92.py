"""Test the PC-only color mailbox through an actual relocated ARM DLL."""
from dataclasses import replace
from struct import pack
import unittest

from pc92_color import convert, BGRA
from test_host92 import ArmCodec, ARENA, DATA, PLANES, VideoDevice, packets, OUTPUT

SRC = 0x1d0010
OUT = 0x270010


class Color(ArmCodec,unittest.TestCase):
    color = True

    def begin(self):
        self.assertEqual(self.call('decoder_open'),0)
        packet=next(iter(packets(31,30,3)))
        self.cpu.mem_write(DATA,packet)
        self.assertEqual(self.call('decoder_step',DATA,len(packet),PLANES),0)
        self.cpu.mem_write(OUT-16,b'\xa5'*(BGRA+32))

    def test_frames(self):
        self.begin()
        data=bytes(range(256))*(OUTPUT//256)
        self.cpu.mem_write(SRC,data)
        self.assertEqual(self.call('decoder_pack',OUT,0,SRC),1)
        self.assertEqual(self.cpu.mem_read(OUT-16,BGRA+32),
                         b'\xa5'*16+convert(data)+b'\xa5'*16)
        self.assertEqual(self.call('decoder_close'),0)
        self.assertEqual(self.call('decoder_pack',OUT,0,SRC),0)
        result=self.host.finish()
        self.assertEqual((result['converted'],result['arm_fallback']),(1,0))

    def test_unavailable_or_short(self):
        self.begin()
        for a,b,c in [(0,0,SRC),(OUT,0,0),(OUT,1,SRC),(OUT,0,SRC+1),
                      (OUT+1,0,SRC),(OUT,0,0x7ffffc)]:
            self.assertEqual(self.call('decoder_pack',a,b,c),0)
        self.assertEqual(self.host.color_miss,1)
        self.assertEqual(self.cpu.mem_read(OUT-16,BGRA+32),b'\xa5'*(BGRA+32))
        self.assertEqual(self.call('decoder_close'),0)
        self.assertRaises(ValueError,self.host.finish)
        self.assertRaises(ValueError,convert,b'\0'*(OUTPUT-1))

    def test_overlap(self):
        self.begin()
        self.assertRaises(ValueError,self.call,'decoder_pack',OUT,0,OUT+16)
        self.assertEqual(self.cpu.mem_read(OUT-16,BGRA+32),b'\xa5'*(BGRA+32))

    def test_reserved(self):
        self.begin()
        self.assertRaises(ValueError,self.call,'decoder_pack',OUT,0,ARENA)
        self.assertEqual(self.cpu.mem_read(OUT-16,BGRA+32),b'\xa5'*(BGRA+32))

    def test_readonly_page(self):
        self.begin()
        self.cpu.mem_write(0x400c,pack('<I',0x300000|0x8c02))
        self.assertEqual(self.call('decoder_pack',OUT,0,SRC),0)
        self.assertEqual(self.host.color_miss,1)
        self.assertEqual(self.cpu.mem_read(OUT-16,BGRA+32),b'\xa5'*(BGRA+32))

    def test_strict_fixture(self):
        self.assertRaises(ValueError,VideoDevice,self.guest,self.fixture)
        self.assertRaises(ValueError,VideoDevice,self.guest,replace(self.fixture,color=0),color=True)
        self.assertRaises(ValueError,VideoDevice,self.guest,self.fixture,color=True,desktop=True)

class Vector(unittest.TestCase):
    def test_windows_host_ownership(self):
        from concurrent.futures import ThreadPoolExecutor
        from color92_pc import native
        color=native()
        data=bytes(range(256))*(OUTPUT//256)
        self.assertEqual(color(data),convert(data))
        self.assertRaises(ValueError,color,data[1:])
        self.assertRaises(ValueError,color,bytearray(data))
        with ThreadPoolExecutor(1) as pool:
            self.assertRaises(ValueError,pool.submit(color,data).result)

    def test_native_geometry_and_overlap(self):
        from ctypes import CDLL, c_void_p, c_uint32, c_int, create_string_buffer, byref
        from color92_pc import native, HOME, PIN
        native()
        f=CDLL(str(HOME/f'color-{PIN}.dll')).oasis_color92
        f.argtypes=[c_void_p,c_uint32,c_void_p,c_uint32]
        f.restype=c_int
        area=create_string_buffer(BGRA+OUTPUT)
        for params in [(None,OUTPUT,area,BGRA),(area,OUTPUT,None,BGRA),
                       (area,OUTPUT-1,byref(area,OUTPUT),BGRA),(area,OUTPUT,byref(area,OUTPUT),BGRA+1),
                       (area,OUTPUT,byref(area,OUTPUT-1),BGRA),(byref(area,BGRA-1),OUTPUT,area,BGRA)]:
            self.assertEqual(f(*params),0)
        self.assertEqual(area.raw,bytes(BGRA+OUTPUT))
        self.assertEqual(f(area,OUTPUT,byref(area,OUTPUT),BGRA),1)
        self.assertEqual(area.raw[OUTPUT:],convert(bytes(OUTPUT)))

class Packed(ArmCodec,unittest.TestCase):
    color=packed=True

    def test_video(self):
        self.assertEqual(self.call('decoder_open'),0)
        self.assertEqual(self.call('decoder_pack',OUT,768000,1600),0)
        for packet in packets(31,30,3):
            self.cpu.mem_write(DATA,packet)
            self.assertEqual(self.call('decoder_step',DATA,len(packet),PLANES),0)
            raw=self.cpu.mem_read(ARENA+524288,OUTPUT)
            expected=bytearray(768000)
            expected[1::2]=raw[:384000]
            for y in range(480):
                j=384000+400*(y//2)
                a,b=y*1600,y*1600+1600
                expected[a:b:4]=raw[j:j+400]
                expected[a+2:b:4]=raw[j+96000:j+96400]
            guard=b'\xa5'*16
            self.cpu.mem_write(OUT-16,b'\xa5'*768032)
            for req in [(OUT,768000,1599),(OUT,768001,1600),(OUT,576000,800),
                        (OUT+1,768000,1600),(ARENA,768000,1600),(0xfffffffc,768000,1600)]:
                self.assertEqual(self.call('decoder_pack',*req),0)
            self.assertEqual(self.cpu.mem_read(OUT-16,768032),b'\xa5'*768032)
            self.assertEqual(self.call('decoder_pack',OUT,768000,1600),1)
            self.assertEqual(self.cpu.mem_read(OUT-16,768032),guard+expected+guard)
            self.assertEqual(self.cpu.mem_read(ARENA+524288,OUTPUT),raw)
        self.assertEqual(self.call('decoder_close'),0)
        result=self.host.finish()
        self.assertEqual((result['converted'],result['arm_fallback']),(3,0))

    def test_desktop_distinct_chroma_and_row_order(self):
        from pc92_color import uyvy, uyvy_desktop
        from random import Random
        source=Random(92).randbytes(OUTPUT)
        self.assertEqual(uyvy_desktop(source),uyvy(source))
        for data in (b'',source[1:],source+b'x'):
            self.assertRaises(ValueError,uyvy_desktop,data)

    def test_desktop_requires_explicit_packed_profile(self):
        from host92_video import VideoDevice
        for options in (dict(desktop=True,color=True,packed=True),
                        dict(direct_desktop=True,color=True,packed=True),
                        dict(direct_desktop=True,desktop=True,color=True),
                        dict(direct_desktop=True,desktop=True,color=True,packed=True,native=True)):
            with self.assertRaises(ValueError):
                VideoDevice(self.guest,self.fixture,**options)
        self.host=VideoDevice(self.guest,self.fixture,desktop=True,color=True,
                              packed=True,direct_desktop=True)
        self.assertIsNone(self.host.digest)
        self.assertIsNone(self.host.color_hash)
        for _ in range(2):
            self.assertEqual(self.call('decoder_open'),0)
            # Leave the first picture unconverted, like a stock interruption.
            for packet in packets(31,30,2):
                self.cpu.mem_write(DATA,packet)
                self.assertEqual(self.call('decoder_step',DATA,len(packet),PLANES),0)
            self.assertEqual(self.call('decoder_pack',OUT,768000,1600),1)
            self.assertEqual(self.call('decoder_close'),0)
        self.assertEqual((self.host.opens,self.host.closes,self.host.colors),(2,2,2))

    def test_stale_after_skipped_picture(self):
        self.assertEqual(self.call('decoder_open'),0)
        for packet in packets(31,30,2):
            self.cpu.mem_write(DATA,packet)
            self.assertEqual(self.call('decoder_step',DATA,len(packet),PLANES),0)
        self.assertEqual(self.call('decoder_pack',OUT,768000,1600),1)
        self.assertRaises(ValueError,self.call,'decoder_pack',OUT,768000,1600)

    def test_stale(self):
        self.assertEqual(self.call('decoder_open'),0)
        packet=next(iter(packets(31,30,3)))
        self.cpu.mem_write(DATA,packet)
        self.assertEqual(self.call('decoder_step',DATA,len(packet),PLANES),0)
        self.assertEqual(self.call('decoder_pack',OUT,768000,1600),1)
        self.assertRaises(ValueError,self.call,'decoder_pack',OUT,768000,1600)
