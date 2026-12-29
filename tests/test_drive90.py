import unittest
from oasis90_drive import viewport, touch


class Operator(unittest.TestCase):
    def test_native_and_scaled(self):
        self.assertEqual(viewport(800, 480), (0, 0, 800, 480))
        for size in [(677, 456), (800, 480), (1600, 900), (1001, 981)]:
            x, y, w, h = rect = viewport(*size)
            self.assertEqual(w*3, h*5)
            self.assertEqual(touch(rect, x, y, False), (0, 0))
            self.assertEqual(touch(rect, x+w//2, y+h//2, False), (400, 240))
            for u, v in [(x-1, y), (x, y-1), (x+w, y), (x, y+h)]:
                self.assertIsNone(touch(rect, u, v, False))
            self.assertEqual(touch(rect, x+w+500, y+h+100, True), (799, 479))

    def test_every_native_coordinate(self):
        r = viewport(800, 480)
        for x in range(800):
            for y in (0, 34, 390, 479):
                self.assertEqual(touch(r, x, y, False), (x, y))
        for y in range(480):
            self.assertEqual(touch(r, 142, y, True), (142, y))
