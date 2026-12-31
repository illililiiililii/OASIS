"""Never slide a recovered frame into the preceding DMA period."""
from unittest import TestCase
from check_a011_head_signal import transfer


def packet(t):
    return [t,t-1,0,0,0,2080]


class Transfers(TestCase):
    def test_stop_splits_zero_samples_and_preserves_transfer_position(self):
        events=[packet(35),[40,None],packet(105),packet(135)]
        self.assertEqual(transfer(events,2019,4161,20),dict(
            transfer_tick=115,offset_in_transfer=1,stop_ticks=[20],zero_frames_per_period=[61,2081]))
        self.assertEqual(transfer(events,2019,2080,20)['zero_frames_per_period'],[61,0])
        self.assertEqual(transfer(events,2080,4160,20)['stop_ticks'],[])

    def test_missing_or_early_active_transfer(self):
        with self.assertRaises(ValueError):transfer([packet(15)],0,2080,5)
        with self.assertRaises(AssertionError):transfer([packet(15)],5,10,16)
        bad=packet(15)
        bad[5]=2079
        with self.assertRaises(AssertionError):transfer([bad],5,10,6)
