"""Decode the actual trial C descriptor with the pinned aasdk schema."""
import ctypes
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from i30_receiver import schema

ROOT = Path(__file__).resolve().parents[1]
ZIG = Path.home() / 'AppData/Local/i30-phase5-tools/zig/zig-x86_64-windows-0.15.2/zig.exe'


@unittest.skipUnless(ZIG.is_file(), 'host Zig compiler required')
class TrialServices(unittest.TestCase):
    def test_c_bytes_decode_as_two_distinct_pcm_services(self):
        header = (ROOT / 'src/ce/experiments/ce_guidance_services.h').as_posix()
        with TemporaryDirectory() as directory:
            path = Path(directory)
            source = path / 'wrapper.c'
            source.write_text(f'#include "{header}"\n'
                              '__declspec(dllexport) int build(uint8_t *p, size_t n) '
                              '{ return i30_trial_audio_services(p, n); }\n', encoding='utf-8')
            dll = path / 'services.dll'
            subprocess.run([str(ZIG), 'cc', '-shared', '-O2', '-o', str(dll), str(source)], check=True)
            lib = ctypes.CDLL(str(dll))
            try:
                lib.build.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
                data = ctypes.create_string_buffer(38)
                self.assertEqual(lib.build(data, 38), 38)
                response = schema.parse(schema.CTL + 'ServiceDiscoveryResponse', data.raw)
                self.assertEqual([item.id for item in response.channels], [6, 7])
                for channel, kind in zip(response.channels, (1, 2)):
                    sink = channel.media_sink_service
                    self.assertEqual(sink.audio_type, kind)
                    self.assertEqual(sink.available_type, 1)
                    self.assertEqual(len(sink.audio_configs), 1)
                    config = sink.audio_configs[0]
                    self.assertEqual((config.sampling_rate, config.number_of_bits, config.number_of_channels),
                                     (16000, 16, 1))
            finally:
                ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(lib._handle))


if __name__ == '__main__':
    unittest.main()
