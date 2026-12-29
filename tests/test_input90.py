import unittest
from oasis90_input import TouchQueue


class TestInputs(unittest.TestCase):
    def test_drag(self):
        q = TouchQueue()
        q.press((120, 20), True)
        for x in range(121, 781):
            q.move((x, 21))
        q.release((781, 20))
        self.assertEqual(q.qsize(), 3)
        self.assertEqual([q.get_nowait() for i in range(3)],
                         [(120, 20, True), (780, 21, True), (781, 20, False)])

    def test_stock_debounce_and_next_press(self):
        q = TouchQueue()
        q.press((390, 390), False)
        q.move((390, 391))
        q.release((390, 391))
        q.press((142, 34), True)
        q.release((142, 34))
        self.assertEqual([q.get_nowait() for i in range(6)], [(390, 390, True)] * 6)
        self.assertEqual([q.get_nowait() for i in range(4)], [
            (390, 391, True), (390, 391, False), (142, 34, True), (142, 34, False)])

    def test_consumer_between_events(self):
        q = TouchQueue()
        q.press((300, 170), True)
        q.move((315, 157))
        self.assertEqual(q.get_nowait(), (300, 170, True))
        self.assertEqual(q.get_nowait(), (315, 157, True))
        q.move((320, 150))
        q.release((320, 150))
        self.assertEqual(q.get_nowait(), (320, 150, True))
        self.assertEqual(q.get_nowait(), (320, 150, False))
        self.assertTrue(q.empty())
