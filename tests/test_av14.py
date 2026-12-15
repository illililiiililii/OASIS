"""Offline checks for the virtual rear timing observer."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from av14_report import interval
from av14_timing import watch_uart
from collections import deque
from av14_touch import Touch, POINT
from av14_active import Active
import pefile
from av13_virtual import WORK


class Av14(unittest.TestCase):
    def test_driver_binding(self):
        from av14_driver import driver_base, SITES, match
        from ce_mmc10 import driver
        import struct
        from pathlib import Path
        rom=Path('D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel')
        if not rom.is_file():
            self.skipTest('Local .061 ROM required')
        _,parts,_=driver(rom)
        base=0xa0340000
        def read(cpu,pc):
            off=pc-base
            for r,data,_,_ in parts:
                if r<=off<=r+len(data)-4:
                    return struct.unpack_from('<I',data,off-r)[0]
        with patch('av14_driver.instruction',side_effect=read):
            for off in (0x13bd0,0x13bd4):
                self.assertEqual(driver_base(None,base+off),base)
            self.assertIsNone(driver_base(None,base+0x13bd8))
            for off,words in SITES.items():
                self.assertTrue(match(None,base+off,words))
                self.assertFalse(match(None,base+off,(words[0],words[1]^1)))
        with patch('av14_driver.instruction',return_value=0):
            self.assertIsNone(driver_base(None,base+0x13bd0))

    def test_monotone(self):
        sample=dict(event='a', rate=16000000, t=0, cpu=0, units=0, idle=0, ticks=0, wakes=0,
                    polls=0, poll_seconds=0, pending_polls=0, pending_bytes=0, cmds=0,
                    read_cmds=0, read=0, sent=0, acks=0)
        b=dict(sample, t=2, units=16000000, ticks=32768, idle=8000000)
        self.assertEqual(interval(sample,b)['idle_advance_ms'], 500)
        for field,val in [('rate',4500000),('units',16000000),('idle',1),('read',-1)]:
            with self.assertRaises(ValueError):
                interval(sample,{**sample,field:val})

    def test_uart(self):
        marks=[]
        fifo=deque([99])
        uart=SimpleNamespace(input=fifo,read=lambda off,size:fifo.popleft() if off==0 and fifo else 0)
        arm=watch_uart(uart,marks.append)
        arm(7,True)
        body=[0x16,7,224,3,149,4,0,7^224^3^149^4]
        fifo.extend(body+[98])
        self.assertEqual(uart.read(20,4),0)
        self.assertEqual(uart.read(0,1),99)
        self.assertFalse(marks)
        self.assertEqual([uart.read(0,1) for _ in body],body)
        self.assertEqual(marks,['uart_first','uart_last'])
        self.assertEqual(list(fifo),[98])
        arm(8,False)
        with self.assertRaises(ValueError):
            arm(9,False)

    def test_touch(self):
        obj=object.__new__(Touch)
        down=dict(x=POINT[0],y=POINT[1],action=0)
        up=dict(down,action=1)
        self.assertTrue(obj.valid_post([down,dict(down,action=2),up]))
        for events in ([],[down],[up,down],[down,up,up],[down,dict(up,x=700)]):
            self.assertFalse(obj.valid_post(events))

    @unittest.skipUnless((WORK/'accel9-ce/probe3/i30sf9.dll').is_file(), 'FF10 fixture required')
    def test_distant_signature(self):
        obj=object.__new__(Active)
        with pefile.PE(str(WORK/'accel9-ce/probe3/i30sf9.dll')) as pe:
            code, = [s for s in pe.sections if s.Name.rstrip(bytes(1)) == b'.text']
            obj.code14 = code.get_data()
            obj.base14 = code.VirtualAddress
        rva=0x1820
        rom=bytearray(obj.code14)
        fake=SimpleNamespace(reg_read=lambda _:0x100000+rva,
                             mem_read=lambda a,n:rom[a:a+n])
        with patch('av14_active.translate',side_effect=lambda _,a:
                   SimpleNamespace(physical=a-0x100000-obj.base14)):
            self.assertEqual(obj.sample14(fake), rva)
            rom[0x11b8-obj.base14] ^= 1
            self.assertIsNone(obj.sample14(fake))
