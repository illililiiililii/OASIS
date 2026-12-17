from pathlib import Path
import unittest
from build_ce_usb import build


class GuidanceBuildGuard(unittest.TestCase):
    def test_device_and_nonisolated_builds_are_rejected(self):
        for options in ({'device_build': True}, {'virtual_lcd_bench': False}):
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, 'Guidance trial'):
                build(Path('unused'), Path('unused'), guidance_trial=True, **options)


if __name__ == '__main__':
    unittest.main()
