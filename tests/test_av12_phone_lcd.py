import unittest
from av12_phone_lcd import correlate


class Samples(unittest.TestCase):
    def setUp(self):
        self.serial = (b'E0 03 95 00 00 0A 0A\n' + b' '*25 +
                       b'E0 03 95 04 00 0A 0A\ni30 CE projection yielded\n'
                       b'ShowCameraInput REARVIEW_STATUS==> (1)\nFF10: closed\n' +
                       b' '*100 + b'E0 03 95 00 00 0A 0A\ni30 CE projection resumed\n'
                       b'FF10: first 800x480\nFF10: DD accepted\n' + b' '*100)
        self.samples = [dict(t=t, uart=u, frame=f, h=str(t))
                        for t,u,f in [(0,30,None),(3,165,0),(4,167,3),
                                      (7,350,None),(8,351,None)]]

    def evaluate(self):
        return correlate(self.serial,self.samples,[(1,2,5,6)])

    def test_distinct(self):
        self.assertEqual(self.evaluate()[0]['rear'],[0,3])

    def test_no_false_positive(self):
        for index,key,value in [(2,'frame',0),(2,'h','3'),(2,'t',6),(2,'uart',1),
                                (1,'frame',None),(4,'black',True),(4,'h','7')]:
            with self.subTest(key=key,value=value):
                self.setUp()
                self.samples[index][key]=value
                with self.assertRaises(ValueError):
                    self.evaluate()

    def test_stale_dd(self):
        self.serial=self.serial.replace(b'FF10: first 800x480\nFF10: DD accepted',
                                       b'FF10: DD accepted\nFF10: first 800x480')
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_no_new_decode(self):
        self.serial=self.serial.replace(b'FF10: first',b'FF10: stale')
        with self.assertRaises(ValueError):
            self.evaluate()
