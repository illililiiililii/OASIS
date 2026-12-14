import unittest
from PIL import Image, ImageDraw
from terra14_lcd_run import marker_candidate


class Marker(unittest.TestCase):
    def test_known_rectangles_and_zero_contrast(self):
        for index in range(36):
            x=index*11
            image=Image.new('RGB',(800,480),(30,60,120))
            ImageDraw.Draw(image).rectangle((x,16,x+63,47),fill=(200,180,150))
            score,actual=marker_candidate(image)
            self.assertEqual(actual,x)
            self.assertGreater(score,5000)
        image=Image.new('RGB',(800,480),(30,60,120))
        score,_=marker_candidate(image)
        self.assertEqual(score,0)


if __name__=='__main__':
    unittest.main()
