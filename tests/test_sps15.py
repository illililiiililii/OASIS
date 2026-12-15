"""AVC parameter prefixes and FF10 memory observer, no guest or physical device."""
from pathlib import Path
from struct import pack
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from sps15 import inspect, instrument, packets, sequence, picture


class SPS15(unittest.TestCase):
    def test_controls(self):
        for level,fps in ((30,27),(31,27),(31,30)):
            packet = next(packets(level,fps,2))
            a = inspect(packet)
            seq, pic = a['sps'], a['pps']
            self.assertEqual(seq['coded'],[800,480])
            self.assertEqual(seq['visible'],[800,480])
            self.assertEqual((seq['profile_idc'],seq['level_idc']),(66,level))
            self.assertEqual(seq['timing']['scale_over_two_ticks'],str(fps))
            self.assertEqual(seq['max_num_ref_frames'],1)
            self.assertEqual(seq['picture_mbs'],1500)
            self.assertEqual((pic['default_l0'],pic['cabac'],a['idr']),(1,0,True))
        with self.assertRaises(ValueError):
            next(packets(30,30,2))

    def test_cropped_cabac(self):
        from verify_ce_vid1_matrix import fixture
        for name,profile in [('main',77),('high',100)]:
            a=inspect(fixture(640,360,name,30,1500)[0][0])
            self.assertEqual(a['sps']['profile_idc'],profile)
            self.assertEqual(a['pps']['cabac'],1)
            self.assertEqual(a['sps']['coded'],[640,368])
            self.assertEqual(a['sps']['visible'],[640,360])

    def test_virtual_uart14(self):
        import av
        import ssl
        from hashlib import sha256
        from verify_gd13my_virtual_phone import StreamingPhone
        source=StreamingPhone(ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER),36,15)
        frame=av.VideoFrame(800,480,'yuv420p')
        for plane,value in zip(frame.planes,(81,90,240)):
            plane.update(bytes([value])*plane.buffer_size)
        luma=memoryview(frame.planes[0])
        for row in range(16,48):
            i=row*frame.planes[0].line_size
            luma[i:i+64]=bytes([235])*64
        frame.pts=0
        packet,=source.encoder.encode(frame)
        data=bytes(packet)
        self.assertEqual(sha256(data).hexdigest(),
                         'eb8c6ee10c926a65fe61ebb584d473636cdda1d0a6a9bd3effb29a8cc39052ca')
        info=inspect(data)
        s=info['sps']
        self.assertEqual((s['profile_idc'],s['level_idc'],s['max_num_ref_frames']),(66,30,1))
        self.assertEqual(s['timing']['scale_over_two_ticks'],'15')
        self.assertEqual((info['pps']['default_l0'],info['pps']['cabac']),(1,0))

    def test_reject(self):
        for malformed in (b'',b'\0'*100,b'\0\0\1\x65\xb8', b'\0\0\1\xe7'):
            with self.assertRaises(ValueError):
                inspect(malformed)
        for fn in (sequence,picture):
            for bad in (b'\x00',b'\0'*12,b'\xff'*1025):
                with self.assertRaises(ValueError):
                    fn(bad)

    def test_live_packet(self):
        import pefile
        from stage_ff10 import WORK,pinned
        dll=WORK/'accel9-ce/probe3/i30sf9.dll'
        if not dll.is_file():
            self.skipTest('isolated FF10 scalar PE needed')
        blob=pinned(dll)
        base=0x40000000
        avpkt=base+0x250000
        data=base+0x260ffa
        with pefile.PE(data=blob) as pe:
            mem=bytearray(pe.get_memory_mapped_image(ImageBase=base))
        mem.extend(bytes(0x300000-len(mem)))
        packet=next(packets(30,27,2))
        mem[0x18e758:0x18e75c]=pack('<I',avpkt)
        mem[avpkt-base+24:avpkt-base+32]=pack('<II',data,len(packet))
        mem[data-base:data-base+len(packet)]=packet
        cpu=SimpleNamespace(reg_read=lambda reg:base+0x1220,
                            mem_read=lambda ptr,n:mem[ptr-base:ptr-base+n])
        with patch('gd13my_arm.translate',side_effect=lambda _,v:SimpleNamespace(physical=v)):
            guest=instrument(object)()
            guest.contains_ram=lambda va,n: base<=va<=base+len(mem)-n
            self.assertEqual(guest.sample15(cpu),inspect(packet))
            mem[0x11b8]^=1
            self.assertIsNone(guest.sample15(cpu))
            mem[0x11b8]^=1
            mem[avpkt-base+28:avpkt-base+32]=pack('<I',524289)
            self.assertIsNone(guest.sample15(cpu))


if __name__=='__main__':
    unittest.main()
