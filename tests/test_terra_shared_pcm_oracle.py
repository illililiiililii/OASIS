"""Independent sine-vector checks for the CE trial's common queue, not CE wire/OS."""
import ctypes
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
import unittest

from test_terra_pc_pcm_oracle import FRAMES, MONO_FRAMES, RATE, tone, interleave
from i30_receiver.audio import pcm_bytes, samples

ROOT = Path(__file__).resolve().parents[1]
ZIG = Path.home() / 'AppData/Local/i30-phase5-tools/zig/zig-x86_64-windows-0.15.2/zig.exe'


def interpolation(values):
    """Independent integer reference: first repeated, then thirds toward zero."""
    previous = values[0]
    out = []
    for value in values:
        for phase in (1, 2, 3):
            numerator = previous * (3 - phase) + value * phase
            out.append(numerator // 3 if numerator >= 0 else -((-numerator) // 3))
        previous = value
    return out


@unittest.skipUnless(ZIG.is_file(), 'host Zig compiler required')
class SharedPcmOracle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = TemporaryDirectory()
        root = Path(cls.temp.name)
        header = (ROOT / 'src/ce/experiments/ce_guidance_channels.h').as_posix()
        source = root / 'wrap.c'
        source.write_text(f'''#include "{header}"
static I30TrialChannels c;
static uint8_t output[3840];
static unsigned mode, writes;
static int ack(void *x, unsigned y, uint32_t z) {{ (void)x; (void)y; (void)z; return 1; }}
static unsigned write_block(void *x, const uint8_t *p, size_t n) {{
 (void)x; if(n!=3840) return 2;
 if(mode==0) {{ for(size_t i=0;i<n;++i) output[i]=p[i]; ++writes; }} return mode;
}}
__declspec(dllexport) void init(void) {{ i30_trial_channels_init(&c); mode=writes=0; }}
__declspec(dllexport) int start(unsigned s, unsigned id) {{ return i30_trial_channels_start(&c,s,id); }}
__declspec(dllexport) int feed(unsigned s, unsigned id, const uint8_t *p, size_t n) {{
 if(i30_trial_channels_receive(&c,s,id,p,n)) return -2;
 return i30_trial_channels_pump(&c,s,ack,0);
}}
__declspec(dllexport) void set_mode(unsigned m) {{ mode=m; }}
__declspec(dllexport) int render(void) {{ return i30_trial_channels_render(&c,write_block,0); }}
__declspec(dllexport) int stop(unsigned mask) {{ return i30_trial_channels_stop(&c,mask); }}
__declspec(dllexport) const uint8_t *data(void) {{ return output; }}
__declspec(dllexport) unsigned count(void) {{ return writes; }}
''', encoding='utf-8')
        libpath = root / 'wrap.dll'
        subprocess.run([str(ZIG), 'cc', '-shared', '-O2', '-o', str(libpath), str(source)], check=True)
        cls.lib = ctypes.CDLL(str(libpath))
        cls.lib.start.argtypes = (ctypes.c_uint, ctypes.c_uint)
        cls.lib.feed.argtypes = (ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_size_t)
        cls.lib.set_mode.argtypes = (ctypes.c_uint,)
        cls.lib.stop.argtypes = (ctypes.c_uint,)
        cls.lib.data.restype = ctypes.c_void_p

    @classmethod
    def tearDownClass(cls):
        ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(cls.lib._handle))
        cls.lib = None
        cls.temp.cleanup()

    def setUp(self):
        self.lib.init()
        self.assertEqual(self.lib.start(0, 10), 0)
        self.assertEqual(self.lib.start(1, 20), 0)

    def feed(self, stream, session, data):
        raw = ctypes.create_string_buffer(data)
        self.assertEqual(self.lib.feed(stream, session, raw, len(data)), 1)

    def test_stereo_guide_sum_exact_and_busy_retry(self):
        left = tone(RATE, FRAMES, 400, 6000)
        right = tone(RATE, FRAMES, 700, 4000)
        voice = tone(16000, MONO_FRAMES, 1200, 3000)
        self.feed(0, 10, interleave(left, right))
        self.feed(1, 20, pcm_bytes(voice))
        self.lib.set_mode(1)
        self.assertEqual(self.lib.render(), 0)
        self.assertEqual(self.lib.count(), 0)
        self.lib.set_mode(0)
        self.assertEqual(self.lib.render(), 1)
        actual = list(samples(ctypes.string_at(self.lib.data(), 3840)))
        guide = interpolation(voice)
        expected = [max(-32768, min(32767, sample + guide[i]))
                    for i, pair in enumerate(zip(left, right)) for sample in pair]
        self.assertEqual(actual, expected)
        self.assertNotEqual(actual[2:40:2], actual[3:40:2])

    def test_clipping_and_global_stop_no_app_queue_residual(self):
        music = tone(RATE, FRAMES, 400, 30000)
        voice = tone(16000, MONO_FRAMES, 400, 30000)
        self.feed(0, 10, interleave(music, music))
        self.feed(1, 20, pcm_bytes(voice))
        self.assertEqual(self.lib.render(), 1)
        output = list(samples(ctypes.string_at(self.lib.data(), 3840)))
        self.assertIn(32767, output)
        self.assertIn(-32768, output)
        self.feed(0, 10, interleave(music, music))
        self.feed(1, 20, pcm_bytes(voice))
        self.assertEqual(self.lib.stop(3), 0)
        self.assertEqual(self.lib.render(), 0)
        self.assertEqual(self.lib.count(), 1)
        self.assertEqual(self.lib.start(0, 10), 0)
        self.feed(0, 10, bytes(3840))
        self.assertEqual(self.lib.render(), 1)
        self.assertFalse(any(ctypes.string_at(self.lib.data(), 3840)))


if __name__ == '__main__':
    unittest.main()
