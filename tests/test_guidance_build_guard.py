from pathlib import Path
import unittest
from build_ce_usb import build


class GuidanceBuildGuard(unittest.TestCase):
    def test_pc_audio_requires_strict_profile_and_join_barrier(self):
        for mode in ('bt','raw','adts','null','lc','join','pace','unknown'):
            for dev in (False,True):
                with self.subTest(mode=mode,dev=dev), self.assertRaisesRegex(ValueError,'audio50'):
                    build(Path('unused'), Path('unused'), dev49=dev,audio50=mode,media_rejoin=True)
        with self.assertRaisesRegex(ValueError,'requires media rejoin'):
            build(Path('unused'), Path('unused'), dev49=True, audio50='pace')
        with self.assertRaisesRegex(ValueError,'join requires media rejoin'):
            build(Path('unused'), Path('unused'), dev49=True, audio50='join')

    def test_ordered_return_requires_bounded_rejoin_without_lab_trace(self):
        for options in (dict(prompt_gap=True), dict(ordered_return=True),
                        dict(ordered_return=True, bounded_exit=True, return_probe=True, media_rejoin=True)):
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, 'Prompt gap|Ordered return|Bounded exit'):
                build(Path('unused'), Path('unused'), **options)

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
