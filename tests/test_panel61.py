import unittest
import test_ce_audio_preemption as arm


@unittest.skipUnless(arm.CC.is_file(), 'ARM GNU required')
class Panel(unittest.TestCase):
    def test_status_and_preview(self):
        arm.AudioPreemption.run_arm(self, 'ce_panel61.c')

    def test_enhanced_usb(self):
        arm.AudioPreemption.run_arm(self, 'ce_backup61.c')

    def test_checked_backup(self):
        arm.AudioPreemption.run_arm(self, 'ce_backup61.c', '-DOASIS_BACKUP75')

    def test_empty_artist(self):
        for flags in ((), ('-DOASIS_BT61',), ('-DOASIS_BT61','-DOASIS_BT85')):
            arm.AudioPreemption.run_arm(self, 'ce_metadata61.c', *flags)
