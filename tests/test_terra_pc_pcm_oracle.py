"""Independent synthetic waveform checks for the existing PC mixer only.

This prepares vectors for the CE mixer; it does not exercise CE, WinMM,
loopback, a phone, OEM focus ownership or a physical speaker.
"""
import math
import struct
import unittest

from i30_receiver.audio import AudioMixer, MUSIC, pcm_bytes, samples

RATE = 48000
FRAMES = 960
MONO_FRAMES = 320


def tone(rate, count, hz, amplitude):
    return [round(amplitude * math.sin(2 * math.pi * hz * n / rate)) for n in range(count)]


def interleave(left, right):
    return pcm_bytes(v for pair in zip(left, right) for v in pair)


class CapturePlayback:
    format = MUSIC

    def __init__(self):
        self.blocks = []
        self.started = self.closed = 0

    def start(self):
        self.started += 1

    def ready(self):
        return True

    def write(self, block):
        self.blocks.append(bytes(block))

    def close(self):
        self.closed += 1


class PcPcmOracle(unittest.TestCase):
    def setUp(self):
        self.playback = CapturePlayback()
        self.mixer = AudioMixer(self.playback)

    def push_music(self, left, right):
        self.mixer.push('audio', interleave(left, right))

    def tick_block(self, now):
        before = len(self.playback.blocks)
        self.mixer.tick(now)
        self.assertEqual(len(self.playback.blocks), before + 1)
        return list(samples(self.playback.blocks[-1]))

    def test_stereo_channels_guidance_duck_and_recovery(self):
        left = tone(RATE, FRAMES, 400, 6000)
        right = tone(RATE, FRAMES, 700, 4000)
        voice = tone(16000, MONO_FRAMES, 1200, 3000)
        self.push_music(left, right)
        self.mixer.push('guidance', pcm_bytes(voice))
        self.mixer.tick(0)
        mixed = self.tick_block(.021)
        expected = [int(v * .25 + voice[i // 3])
                    for i, pair in enumerate(zip(left, right)) for v in pair]
        self.assertEqual(mixed, expected)
        self.assertNotEqual(mixed[2:40:2], mixed[3:40:2])
        for index in range(1, 5):
            self.push_music(left, right)
            block = self.tick_block(.021 + index * .021)
            gain = .25 if index < 4 else 1.0
            self.assertEqual(block, [int(v * gain) for pair in zip(left, right) for v in pair])

    def test_clipping_with_sine_and_clear_on_global_stop(self):
        music = tone(RATE, FRAMES, 400, 30000)
        voice = tone(16000, MONO_FRAMES, 400, 30000)
        self.push_music(music, music)
        self.mixer.push('guidance', pcm_bytes(voice))
        self.mixer.tick(0)
        result = self.tick_block(.021)
        self.assertIn(32767, result)
        self.assertIn(-32768, result)
        self.push_music(music, music)
        self.mixer.push('guidance', pcm_bytes(voice))
        self.mixer.close()  # Models caller-requested global stop, not OEM rear detection.
        self.assertEqual([len(q) for q in self.mixer.queues.values()], [0, 0])
        before = len(self.playback.blocks)
        self.mixer.tick(.2)
        self.assertEqual(len(self.playback.blocks), before)
        self.push_music([0] * FRAMES, [0] * FRAMES)
        self.mixer.tick(.3)
        restarted = self.tick_block(.321)
        self.assertFalse(any(restarted))
        self.assertEqual(self.playback.closed, 1)


if __name__ == '__main__':
    unittest.main()
