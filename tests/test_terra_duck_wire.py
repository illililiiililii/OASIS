"""Independent signed-integer waveform oracle for virtual CE duck/restore."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from i30_receiver.audio import pcm_bytes
from test_terra_pc_pcm_oracle import FRAMES, MONO_FRAMES, RATE, interleave, tone
from test_terra_shared_pcm_oracle import interpolation
import test_ce_audio_preemption as arm
from test_ce_audio_preemption import CC


def toward_zero(numerator, denominator):
    return numerator // denominator if numerator >= 0 else -((-numerator) // denominator)


def limited(value):
    return max(-32768, min(32767, value))


@unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
class CeDuckingWaveform(unittest.TestCase):
    def test_stereo_tail_busy_retry_and_restore(self):
        for amplitude in (6000, 30000):
            with self.subTest(amplitude=amplitude):
                run_vector(400, 700 if amplitude == 6000 else 400,
                           1200 if amplitude == 6000 else 400, amplitude, amplitude)


    def test_short_packet_skew(self):
        run_vector(400,700,1200,6000,6000,paired=True)


def run_vector(left_hz, right_hz, voice_hz, amplitude, voice_amplitude, paired=False):
    with TemporaryDirectory() as directory:
        left = tone(RATE, FRAMES, left_hz, amplitude)
        right = tone(RATE, FRAMES, right_hz, amplitude)
        voice = tone(16000, MONO_FRAMES + 3, voice_hz, voice_amplitude)[3:]
        upsampled = interpolation(voice)
        first, previous = voice[0], voice[-1]
        tail = [toward_zero(previous * 2 + first, 3),
                toward_zero(previous + first * 2, 3), first, first, first, first]
        duck = pcm_bytes(limited(toward_zero(v, 4) + upsampled[i])
                         for i, pair in enumerate(zip(left, right)) for v in pair)
        tail_expected = pcm_bytes(limited(toward_zero(v, 4) + tail[i]) if i < 6 else v
                                  for i, pair in enumerate(zip(left, right)) for v in pair)
        vectors = {'music_input': interleave(left, right), 'guide_input': pcm_bytes(voice),
                   'expected_duck': duck, 'expected_tail': tail_expected}
        header = '\n'.join('static const unsigned char %s[] = {%s};' %
                           (name, ','.join(map(str, data))) for name, data in vectors.items())
        Path(directory, 'terra_duck_vectors.h').write_text(header, encoding='ascii')
        actual = arm.AudioPreemption().run_arm('ce_terra_duck_wire.c', '-I' + directory,
                                                 '-DOASIS_HOST_CAPTURE', *(['-DOASIS_JOIN_20'] if paired else []))
        if actual != duck:
            raise AssertionError('CE mixed bytes do not match the reference')
        return actual


if __name__ == '__main__':
    unittest.main()
