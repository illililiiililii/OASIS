from pathlib import Path
import unittest
from build_ce_usb import build


class GuidanceBuildGuard(unittest.TestCase):
    def test_device_guidance_requires_complete_native_stack(self):
        config = dict(device_build=True, audio_playback=True, bearssl_source=Path('unused'),
                      h264_source=Path('unused'), usb_guidance=True)
        for option in ('device_build','audio_playback','bearssl_source','h264_source',
                       'virtual_lcd_bench','guidance_trial','settings_only'):
            with self.subTest(option=option), self.assertRaisesRegex(ValueError, 'USB guidance'):
                build(Path('unused'), Path('unused'), **{**config, option: option not in config})

    def test_device_and_nonisolated_builds_are_rejected(self):
        for options in ({'device_build': True}, {'virtual_lcd_bench': False}):
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, 'Guidance trial'):
                build(Path('unused'), Path('unused'), guidance_trial=True, **options)


if __name__ == '__main__':
    unittest.main()
