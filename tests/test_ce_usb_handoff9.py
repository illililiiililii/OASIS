"""ARM regression for automatic handoff revocation and failed listener teardown."""
import unittest
import test_ce_audio_preemption as arm


@unittest.skipUnless(arm.CC.is_file(), 'ARM GNU compiler required')
class AutomaticHandoff(unittest.TestCase):
    def test_listener(self):
        arm.AudioPreemption().run_arm('ce_usb_handoff9.c')


if __name__ == '__main__':
    unittest.main()
