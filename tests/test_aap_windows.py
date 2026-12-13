import json
import unittest

from tools.summarize_aap_windows import summarize


def window(ms, channels, invalid=0):
    return "AAP USB IN " + json.dumps(dict(
        window_host_ms=ms, protected_frames=channels,
        protected_bytes={key: count * 2000 for key, count in channels.items()},
        audio_frame_length_bands={"1024+": channels.get("4", 0)},
        invalid_headers=invalid))


class Windows(unittest.TestCase):
    def test_boundaries(self):
        result = summarize(["noise", window(4000, {"4": 1}), window(1000, {"4": 2}),
                            window(6000, {"3": 1, "4": 5}), window(3000, {"4": 4}),
                            window(6000, {"4": 3}, 1), window(1000, {"5": 2})])
        self.assertEqual(result["longest_only_large_playback"],
                         dict(ms=5000, frames=3, protected_bytes=6000, bytes_per_second=1200))
        self.assertEqual((result["video_in"], result["playback_in"], result["mic_in"]), (1, 15, 2))
        self.assertEqual(result["invalid_headers"], 1)

    def test_final_and_empty(self):
        self.assertEqual(summarize([window(100, {"4": 2})])["longest_only_large_playback"]["ms"], 100)
        self.assertIsNone(summarize([window(100, {"5": 1})])["longest_only_large_playback"]["bytes_per_second"])
        for lines in ([], [window(-1, {})], [window(10, {"3": -1})]):
            with self.assertRaises(ValueError):
                summarize(lines)
