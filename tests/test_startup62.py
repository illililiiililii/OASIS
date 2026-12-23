"""Offline ARM tests. Fake HKCU and CE markers never touch a real registry or device."""
import unittest

import test_ce_audio_preemption as arm


@unittest.skipUnless(arm.CC.is_file(), 'ARM GNU compiler required')
class Startup62(unittest.TestCase):
    def test_home_and_import_writer(self):
        arm.AudioPreemption.run_arm(self,'ce_startup62.c','-DOASIS_HOME62')

    def test_stock_settings_owner_and_writer(self):
        # Specialize the stock command to StartOnHome so the link does not need
        # any unrelated WinCE file, clock-window or GDI implementations.
        arm.AudioPreemption.run_arm(self,'ce_startup62.c','-DOASIS_HOME62',
                                    '-DNATIVE_SETTINGS','-O3','-flto')
