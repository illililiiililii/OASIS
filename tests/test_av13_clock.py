import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
import json

from av13_clock import instrument
from av13_report import report


class Fake:
    def __init__(self, root):
        self.output=Path(root)/'run.png'
        self.rear_camera=NS(frames=0,completed_irqs=0,rejected=0)
        self.uart=NS(output=bytearray())
        self.card=NS(bytes_read=0)
        self.micom=NS(report_rear_view=self.micom_reply)
        self.clock_units=self.next_poll_units=0
        self.calls=[]
        self.last_frame=None

    def micom_reply(self,reverse_gear=False):
        self.calls.append(reverse_gear)

    def clock_ticks(self):
        return self.clock_units

    def poll_devices(self,cpu):
        self.clock_units+=1


class TimingTest(unittest.TestCase):
    def test_viewer_pixels(self):
        from av9_lcd import lcd_pixels
        from gd13my_display import scanout_png
        from io import BytesIO
        from PIL import Image
        size=(800,480)
        rgb=bytes(range(256))*4500
        encoded=b'P6\n800 480\n255\n'+rgb
        self.assertEqual(lcd_pixels(size, encoded).tobytes(), rgb)
        self.assertEqual(Image.open(BytesIO(scanout_png(*size,encoded))).tobytes(), rgb)
        for data in (rgb,encoded[:-1],encoded+b'x',b'P5'+encoded[2:]):
            with self.assertRaises(ValueError):
                lcd_pixels(size,data)

    def test_boot_and_split(self):
        with TemporaryDirectory() as folder:
            device=instrument(Fake)(folder)
            signal=device.micom.report_rear_view
            signal()
            signal(reverse_gear=True)
            for fragment in (b'E0 03 95 ', b'04',b' ShowCameraInput START'):
                device.uart.output.extend(fragment)
                device.poll_devices(None)
            signal(False)
            self.assertEqual(device.calls,[False,True,False])
            rows=list(map(json.loads, device.trace13.read_text().splitlines()))
            self.assertEqual([r['event'] for r in rows],['observer','on','rx_on','show','off'])
            events=report(rows)
            self.assertFalse(events[0]['two_new_samples'])
            self.assertFalse(events[1]['aa_restart_and_changes'])

    def test_duplicate_and_wrong_clock(self):
        events='observer on rx_on sys av check open init signal overlay show capture lcd lcd off rx_off resume decode dd changed changed'
        rows=[dict(event=name,t=i/100,cpu=i/200,ticks=i*32,rate=4500000,
                   uart=i,read=0,frames=max(i-10,0),rejected=0,number=i)
              for i,name in enumerate(events.split())]
        self.assertFalse(report(rows)[0]['two_new_samples'])
        rows[0]['pixels']='P6'
        first,second=report(rows)
        self.assertTrue(first['two_new_samples'])
        self.assertTrue(second['aa_restart_and_changes'])
        rows[7]['event'],rows[8]['event']='overlay','signal'
        self.assertFalse(report(rows)[0]['two_new_samples'])
        rows[7]['event'],rows[8]['event']='signal','overlay'
        rows[13]['number']=rows[12]['number']
        self.assertFalse(report(rows)[0]['two_new_samples'])
        rows[2]['rate']=64000000
        with self.assertRaises(ValueError):
            report(rows)
