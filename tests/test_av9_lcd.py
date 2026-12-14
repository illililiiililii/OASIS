"""Synthetic camera digits and freeze/replay detection."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from PIL import Image, ImageDraw
from gd13my_countdown import GLYPHS
from av9_lcd import camera_number
from verify_av9_lcd import verify


def pattern(n):
    image=Image.new('RGB',(800,480))
    pen=ImageDraw.Draw(image)
    for i,c in enumerate(f'FRAME {n:03d}'):
        if c==' ':
            continue
        for j,v in enumerate(GLYPHS[c]):
            if v=='1':
                x,y=round(51.5+20.57*(i*4+j%3)),round(307.5+18.2*(j//3))
                pen.rectangle((x,y,x+19,y+17),fill='white')
    pen.line((40,350,660,375),fill='red',width=10)
    return image


class Camera(unittest.TestCase):
    def test_digits(self):
        for i in range(300):
            self.assertEqual(camera_number(pattern(i)),i)
        self.assertIsNone(camera_number(pattern(300)))
        self.assertIsNone(camera_number(Image.new('RGB',(800,480))))

    @patch('verify_av9_lcd.summarize',return_value={})
    def test_two_images(self,_):
        with TemporaryDirectory() as root:
            p=Path(root)
            for first,second,claimed,valid in [(299,0,0,True),(2,2,2,False),(4,3,3,False),(2,2,3,False)]:
                pattern(first).save(p/'test.rear1.png')
                pattern(second).save(p/'test.rear2.png')
                rows=[dict(kind='queued',key='reverse',host=1,ticks=1)]
                for j,index in enumerate((first,claimed),2):
                    rows.append(dict(kind='scanout',host=j,captured=j-.1,frame=index,changed=j,ticks=j))
                rows.append(dict(kind='queued',key='reverse',host=4))
                (p/'test.av8.jsonl').write_text('\n'.join(map(json.dumps,rows)))
                if valid:
                    self.assertEqual(verify(p)['lcd'][1]['number'],0)
                else:
                    with self.assertRaises(ValueError):
                        verify(p)
