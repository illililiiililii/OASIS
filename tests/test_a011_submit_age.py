from unittest import TestCase
from check_a011_submit_age import divide


class SubmitTiming(TestCase):
    def test_clip_to_the_queued_picture(self):
        reads=[[8,4],[12,3],[16,10],[30,4]]
        self.assertEqual(divide(10,15,22,24,reads),(5,6))
        self.assertEqual(divide(10,10,10,10,[]),(0,0))

    def test_ready_is_between_messages(self):
        with self.assertRaises(ValueError):
            divide(0,3,7,8,[[1,5]])
        self.assertEqual(divide(0,3,7,8,[[1,2],[3,4]]),(2,4))

    def test_invalid_samples(self):
        for samples in ([[3,0]],[[3,4],[5,1]],[[5,1],[1,3]]):
            with self.assertRaises(ValueError):
                divide(0,2,4,4,samples)
        for stamps in ((0,3,2,4),(3,2,4,5),(0,1,4,3)):
            with self.assertRaises(ValueError):
                divide(*stamps,[])
