import json
import unittest
from pathlib import Path
from oasis78_composite import explain


class CameraTrace(unittest.TestCase):
    def setUp(self):
        path=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis78/composition.json'
        self.rows=json.loads(path.read_bytes())

    def test_late_numbers_cannot_pass_initial_check(self):
        r=explain(self.rows)
        self.assertEqual((r['masked_edges'],r['unverified_edges']),(40,6))
        self.assertEqual((r['first_seq'],r['first_number'],r['elapsed_ticks']),(24,23,22288))
        self.assertEqual(r['first_eight'],'missing acquisition evidence')
        self.assertEqual(r['extended'],'unverified LCD')
        self.assertEqual(r['after_clear'],2)

    def test_camera_key_control_without_guest(self):
        # Never change a guest register or hide the real warning graphics.
        # Hold each exact raw frame constant and vary a private RGB565 array.
        from gd13my_countdown import countdown_luma
        from gd13my_display import LcdDisplay
        from hashlib import sha256
        from oasis78_composite import BLACK
        d=LcdDisplay()
        screen=(479<<16)|799
        d.active=(0x84000000,0,screen,13,1601,1)
        d.uyvy=((0,)*7,(0x84177000,0,screen,0x77,41,1,(475<<16)|699))
        d.global_alpha=(255,255)
        d.color_key=0xf818
        def contains(addr,size):
            return (addr,size) in ((0x84000000,1534400),(0x84177000,685400))
        def read(addr,size):
            self.assertTrue(contains(addr,size))
            return frames[addr][:size]
        def capture():
            return sha256(d._capture_rgb(read,contains)[1][-1152000:]).hexdigest()
        for r in self.rows[1:-2:2]:
            y=countdown_luma(r['expected'],720,576)
            uyvy=bytearray(b'\x80\x00'*len(y))
            uyvy[1::2]=y
            frames={0x84000000:bytes(1534400),0x84177000:bytes(uyvy)}
            self.assertEqual(capture(),BLACK)
            frames[0x84000000]=b'\x18\xf8'*767200
            self.assertEqual(capture(),r['video'])
            frames[0x84000000]=bytes(1534400)
            self.assertEqual(capture(),BLACK)

    def test_reject_changes_after_first_partial_lcd(self):
        for index,name,value in [(47,'video_number',0),(47,'asserted',False),(48,'epoch',2),
                                 (49,'keys',0),(49,'number',23),(50,'key',0),(-1,'ticks',1)]:
            with self.subTest(index=index,field=name):
                items=self.rows.copy()
                items[index]=dict(items[index],**{name:value})
                with self.assertRaises(ValueError):
                    explain(items)
        for end in (-1,-2):
            with self.assertRaises(ValueError):
                explain(self.rows[:end])
