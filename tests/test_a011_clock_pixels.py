"""Clock attribution is a diagnostic. It cannot promote a failed full-screen comparison."""
import unittest
from check_a011_clock_pixels import FACES,face,compare


class ClockPixels(unittest.TestCase):
    def test_wrong_clock_or_glyph_fails(self):
        for kind,other in [('home','map'),('map','home')]:
            for minute,pin in FACES[kind][1].items():
                start=minute*60*32768
                end=start+60*32768
                for tick in (start,end-1):
                    self.assertEqual(face(kind,tick,pin),'09:%02d'%minute)
                for tick,digest in [(start-1,pin),(end,pin),(start,'0'*64),
                                    (start,FACES[other][1][minute]),(0,None)]:
                    with self.assertRaises(ValueError):face(kind,tick,digest)

    def test_no_arbitrary_recording(self):
        for source in ('r11','2224','r13-tuner'):
            with self.assertRaises(ValueError):compare(source)
