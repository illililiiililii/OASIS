"""ARM CE WaveOut ownership with a simulated unreturned rear-transition buffer."""
import unittest
import test_ce_audio_preemption as arm
from test_ce_audio_preemption import CC


@unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
class RearWaveOwnership(unittest.TestCase):
    def test_unreturned_driver_buffer_survives_failed_reset(self):
        arm.AudioPreemption().run_arm('ce_terra_rear_wave.c')


if __name__ == '__main__':
    unittest.main()
