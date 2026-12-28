"""Keep actual silence. Only a capture-only observer can omit a padded tail."""
import unittest
from gd13my_guest_audio import GuestAudioOutput, GuestAudioSettings, GUIDANCE_DEVICE, WODM_RESET
from i30_receiver.audio import MUSIC, pcm_bytes


def stream(exact=True):
    out = GuestAudioOutput(None, GuestAudioSettings(volume=1, capture_only=True, exact_capture=exact))
    out.set_stock_media(False, 35)
    out.open_stream(0, 0, MUSIC, 16)
    return out


class Capture(unittest.TestCase):
    def test_short_dma_fragments_keep_silence_and_boundaries(self):
        for exact in (False, True):
            out = stream(exact)
            pairs = ([160, -172], [0, 0], [0, -17])
            chunks = [pcm_bytes(pair * n) for pair, n in zip(pairs, (344, 41, 960))]
            for raw in chunks:
                out.push(0, raw)
                self.assertEqual(out.take_block(), raw if exact else raw.ljust(3840, b'\0'))
            self.assertIsNone(out.take_block())
            self.assertEqual(out.stats['source_span_frames'], 1345)
            self.assertEqual(out.stats['padded_frames'], 0 if exact else 1535)
            self.assertEqual(out.stats['partial_blocks'], 2)

    def test_lockstep_and_reset(self):
        out = stream()
        out.open_stream(2, GUIDANCE_DEVICE, MUSIC, 16)
        out.push(0, pcm_bytes([300, 200] * 7))
        out.push(2, pcm_bytes([110, -100] * 12))
        chunk = out.take_block()
        self.assertEqual(len(chunk), 48)
        self.assertEqual(chunk[28:], pcm_bytes([110, -100] * 5))
        self.assertEqual(out.stats['source_span_frames'], 12)
        out.push(0, bytes(60))
        out.control(0, 0, WODM_RESET, 0)
        self.assertIsNone(out.take_block())
        self.assertEqual(out.stats['reset_discard_bytes'], 60)
        out.set_stock_media(True, 0)
        out.push(0, pcm_bytes([127, -121] * 19))
        self.assertEqual(out.take_block(), bytes(76))

    def test_speaker_is_fixed(self):
        with self.assertRaises(ValueError):
            GuestAudioOutput(None, GuestAudioSettings(exact_capture=True))
