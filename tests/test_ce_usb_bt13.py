"""A retained or failed key must not publish a projection session."""
import unittest
import test_ce_audio_preemption as arm


@unittest.skipUnless(arm.CC.is_file(), 'ARM GNU compiler required')
class RegistrationRetry(unittest.TestCase):
    def test_retry_after_failed_new_and_reused_key_close(self):
        arm.AudioPreemption().run_arm('ce_usb_bt13.c')


if __name__ == '__main__':
    unittest.main()
