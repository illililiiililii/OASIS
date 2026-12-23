import unittest

import test_ce_audio_preemption as arm


@unittest.skipUnless(arm.CC.is_file(), 'ARM GNU required')
class Settings63(unittest.TestCase):
    def test_home_and_native_hit_zones(self):
        arm.AudioPreemption.run_arm(self, 'ce_settings63.c')

    def test_startup_guard_on_integrated_build(self):
        arm.AudioPreemption.run_arm(self, 'ce_startup62.c', '-DOASIS_HOME62',
                                    '-DOASIS_SETTINGS63', '-DNATIVE_SETTINGS', '-O3', '-flto')
