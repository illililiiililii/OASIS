"""Run Sol CE projection loop with independently generated sine vectors."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from i30_receiver.audio import pcm_bytes
from test_terra_pc_pcm_oracle import FRAMES, MONO_FRAMES, RATE, interleave, tone
from test_terra_shared_pcm_oracle import interpolation
import test_ce_audio_preemption as arm
from test_ce_audio_preemption import CC


@unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
class CeMixedWaveform(unittest.TestCase):
    def test_distinct_stereo_and_saturating_sine(self):
        for left_hz, right_hz, voice_hz, amplitude in ((400, 700, 1200, 6000),
                                                       (400, 400, 400, 30000)):
            with self.subTest(amplitude=amplitude), TemporaryDirectory() as directory:
                left = tone(RATE, FRAMES, left_hz, amplitude)
                right = tone(RATE, FRAMES, right_hz, amplitude)
                voice = tone(16000, MONO_FRAMES, voice_hz, amplitude)
                guide = interpolation(voice)
                def attenuated(sample):
                    magnitude = abs(sample) // 4
                    return -magnitude if sample < 0 else magnitude

                expected = pcm_bytes(max(-32768, min(32767, attenuated(v) + guide[i]))
                                     for i, pair in enumerate(zip(left, right)) for v in pair)
                vectors = {'music_input': interleave(left, right),
                           'guide_input': pcm_bytes(voice), 'expected_mixed': expected}
                header = '\n'.join('static const unsigned char %s[] = {%s};' %
                                   (name, ','.join(map(str, data))) for name, data in vectors.items())
                Path(directory, 'terra_pcm_vectors.h').write_text(header, encoding='ascii')
                arm.AudioPreemption().run_arm('ce_terra_mix_wire.c', '-I' + directory)


if __name__ == '__main__':
    unittest.main()
