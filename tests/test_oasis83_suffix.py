import unittest
from test_oasis81_in import event
from oasis83_suffix import estimate


class Suffix(unittest.TestCase):
    def test_clipped_first_and_unknown_prefetch(self):
        rows=[event(1,64,512,4),event(2,95,c=3),event(3,65,512,512),
              event(4,64,512,0),event(5,65,16,512),event(6,64,512,51),
              event(7,65,0,512),event(8,95,c=3)]
        got=estimate(rows,1,7)
        self.assertEqual((got['saved_min'],got['saved_max']),(508,523))
        self.assertEqual((got['bytes'],got['returns']),(528,3))

    def test_no_speculative_batch(self):
        for capacity in (0,7):
            rows=[event(1,64,1024,capacity),event(2,95,c=3),event(3,65,32,1024),
                  event(4,95,c=3)]
            with self.assertRaises(ValueError):
                estimate(rows,1,3)
