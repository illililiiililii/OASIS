"""Host cross-check of the isolated CE guidance converter, never a device test."""
import ctypes
from pathlib import Path
import random
import struct
import subprocess
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
ZIG = Path.home() / 'AppData/Local/i30-phase5-tools/zig/zig-x86_64-windows-0.15.2/zig.exe'


class State(ctypes.Structure):
    _fields_ = [('previous', ctypes.c_int32), ('current', ctypes.c_int32),
                ('have_previous', ctypes.c_uint), ('phase', ctypes.c_uint)]


def reference(values):
    out = []
    previous = None
    for current in values:
        if previous is None:
            previous = current
        for phase in (1, 2, 3):
            numerator = previous * (3 - phase) + current * phase
            sample = numerator // 3 if numerator >= 0 else -((-numerator) // 3)
            out.extend((sample, sample))
        previous = current
    return struct.pack('<' + 'h' * len(out), *out)


@unittest.skipUnless(ZIG.is_file(), 'host Zig compiler required')
class GuidanceResampler(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = TemporaryDirectory()
        path = Path(cls.temp.name)
        header = (ROOT / 'src/ce/experiments/ce_guidance_resample.h').as_posix()
        source = path / 'wrapper.c'
        source.write_text(f'''#include "{header}"
__declspec(dllexport) int convert(I30GuidanceResampler *s, const uint8_t *i, size_t n,
                                  uint8_t *o, size_t c, size_t *a, size_t *b) {{
    return i30_guidance_convert(s, i, n, o, c, a, b);
}}
__declspec(dllexport) void reset(I30GuidanceResampler *s) {{ i30_guidance_reset(s); }}
''', encoding='utf-8')
        library = path / 'resample.dll'
        subprocess.run([str(ZIG), 'cc', '-shared', '-O2', '-o', str(library), str(source)], check=True)
        cls.lib = ctypes.CDLL(str(library))
        cls.lib.convert.argtypes = [ctypes.POINTER(State), ctypes.c_void_p, ctypes.c_size_t,
                                    ctypes.c_void_p, ctypes.c_size_t,
                                    ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(ctypes.c_size_t)]
        cls.lib.convert.restype = ctypes.c_int
        cls.lib.reset.argtypes = [ctypes.POINTER(State)]

    @classmethod
    def tearDownClass(cls):
        ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(cls.lib._handle))
        cls.lib = None
        cls.temp.cleanup()

    def call(self, state, data, capacity):
        input_buf = ctypes.create_string_buffer(data) if data else None
        output_buf = ctypes.create_string_buffer(b'\xa5' * (capacity + 8), capacity + 8)
        consumed = ctypes.c_size_t(99)
        produced = ctypes.c_size_t(99)
        status = self.lib.convert(ctypes.byref(state), input_buf, len(data), output_buf, capacity,
                                  ctypes.byref(consumed), ctypes.byref(produced))
        self.assertLessEqual(produced.value, capacity)
        self.assertEqual(output_buf.raw[produced.value:], b'\xa5' * (capacity + 8 - produced.value))
        return status, consumed.value, output_buf.raw[:produced.value]

    def test_random_extremes_full_and_fragmented_are_sample_exact(self):
        rng = random.Random(761)
        values = [0, -1, -2, 1, 32767, -32768, -32768, 32767] + [rng.randint(-32768, 32767) for _ in range(256)]
        data = struct.pack('<' + 'h' * len(values), *values)
        whole = State()
        status, consumed, result = self.call(whole, data, len(values) * 12)
        self.assertEqual((status, consumed, result), (0, len(data), reference(values)))
        split = State()
        position = 0
        chunks = []
        capacities = (0, 3, 4, 5, 8, 12, 17, 32)
        for i in range(len(values) * 12):
            fragment = data[position:position + 2]
            status, used, result = self.call(split, fragment, capacities[i % len(capacities)])
            self.assertEqual(status, 0)
            self.assertIn(used, (0, 2))
            position += used
            chunks.append(result)
            if position == len(data) and not split.phase:
                break
        self.assertEqual(position, len(data))
        self.assertEqual(b''.join(chunks), reference(values))

    def test_reset_discards_pending_and_invalid_input_preserves_state(self):
        state = State()
        self.assertEqual(self.call(state, struct.pack('<h', 32767), 4)[:2], (0, 2))
        self.assertNotEqual(state.phase, 0)
        saved = bytes(state)
        self.assertEqual(self.call(state, b'\x01', 12)[:2], (-1, 0))
        self.assertEqual(bytes(state), saved)
        self.lib.reset(ctypes.byref(state))
        status, used, output = self.call(state, struct.pack('<h', -32768), 12)
        self.assertEqual((status, used, output), (0, 2, reference([-32768])))

    def test_host_matches_arm_golden_vector_sample_for_sample(self):
        values = [3000, -3000, 32767, -32768, -2, 0]
        golden = [3000, 3000, 3000, 1000, -1000, -3000, 8922, 20844, 32767,
                  10922, -10923, -32768, -21846, -10924, -2, -1, 0, 0]
        state = State()
        data = struct.pack('<6h', *values)
        status, used, output = self.call(state, data, 72)
        self.assertEqual((status, used), (0, len(data)))
        actual = struct.unpack('<36h', output)
        self.assertEqual(list(actual), [sample for value in golden for sample in (value, value)])

    def test_pc_runs_the_same_pcm_queue_fixture_as_arm(self):
        path = Path(self.temp.name)
        source = path / 'queue_wrapper.c'
        fixture = (ROOT / 'tests/ce_pcm_queue.c').as_posix()
        source.write_text(f'#include "{fixture}"\nint main(void) {{ return exercise(); }}\n', encoding='utf-8')
        program = path / 'queue_fixture.exe'
        subprocess.run([str(ZIG), 'cc', '-O2', '-o', str(program), str(source)], check=True)
        result = subprocess.run([str(program)], check=False)
        self.assertEqual(result.returncode, 0)


if __name__ == '__main__':
    unittest.main()
