import unittest
import test_ce_audio_preemption as arm


@unittest.skipUnless(arm.CC.is_file(),'requires GNU ARM')
class Route62(unittest.TestCase):
    def test_owner_and_key_matrix(self):
        arm.AudioPreemption.run_arm(self,'ce_route62.c')
