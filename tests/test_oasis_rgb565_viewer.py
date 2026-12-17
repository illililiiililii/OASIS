import os
import struct
import unittest
from pathlib import Path
from types import SimpleNamespace
from gd13my_display import LcdDisplay, uyvy_rgb_software
from view_gd13my import configure_native_rgb565

DLL = Path(os.environ.get('OASIS_RGB565_DLL', 'build/oasis-research/oasis-rgb565-key.dll'))
FRONT, BACK, CAMERA = 0x10000000, 0x11000000, 0x12000000
W, H, KEY = 800, 480, 0xf818
GEOM = (H - 1) << 16 | (W - 1)


class Memory:
    def __init__(self):
        self.data = {FRONT: bytearray(3200 * (H - 1) + 1600),
                     BACK: bytearray(b'\x1f\x00' * (W * H)),
                     CAMERA: bytearray(b'\x80\x80\x80\x80' * (W * H // 2))}
        self.fail = None
        self.short = None
        self.reads = []

    def mem_read(self, address, size):
        self.reads.append((address, size))
        if address == self.fail:
            raise OSError('synthetic read failure')
        return self.data[address][:size - 2 if address == self.short else size]

    def contains(self, address, size):
        return address in self.data and size <= len(self.data[address])


def display():
    d = LcdDisplay()
    d.active = (FRONT, 0, GEOM, 0x0d, 1601, 1)
    d.video = (BACK, 0, GEOM, 0x0d, 1, 1)
    d.color_key = KEY
    d.uyvy_converter = uyvy_rgb_software
    return d


@unittest.skipUnless(DLL.is_file(), 'experimental DLL not built')
class ViewerNativeKeyTests(unittest.TestCase):
    def test_full_capture_dynamic_cache_and_camera(self):
        cpu, reference, trial = Memory(), display(), display()
        helper = configure_native_rgb565(SimpleNamespace(cpu=cpu, display=trial), DLL.resolve())
        self.assertIsNotNone(helper)
        def check():
            cpu.reads.clear()
            expected = reference.capture_rgb(cpu.mem_read, cpu.contains)
            reads = list(cpu.reads)
            cpu.reads.clear()
            actual = trial.capture_rgb(cpu.mem_read, cpu.contains)
            self.assertEqual(actual, expected)
            self.assertEqual(cpu.reads, reads)
            return actual
        # No key means no backdrop access or native blend.
        check()
        self.assertEqual(helper.calls, 0)
        # All key and mixed front, followed by an unchanged cache hit.
        for y in range(H):
            cpu.data[FRONT][3200 * y:3200 * y + 1600] = struct.pack('<H', KEY) * W
        check()
        self.assertEqual(helper.calls, 1)
        for y in range(H):
            cpu.data[FRONT][3200 * y:3200 * y + 1600:4] = bytes(W // 2)
        check()
        self.assertEqual(helper.calls, 2)
        check()
        self.assertEqual(helper.calls, 2)
        cpu.data[BACK][0:2] = b'\xe0\x07'
        check()
        self.assertEqual(helper.calls, 3)
        # UYVY video and alpha stay on the existing rendering path.
        camera = (CAMERA, 0, GEOM, 0x17, 1, 1, GEOM)
        reference.uyvy = trial.uyvy = (camera,)
        check()
        self.assertEqual(helper.calls, 4)
        reference.global_alpha = trial.global_alpha = (128, 128)
        check()
        self.assertEqual(helper.calls, 5)
        # Unsupported size is rejected equally by both display layouts.
        reference.active = trial.active = (FRONT, 0, GEOM, 0x0d, 1, 0)
        self.assertEqual(check()[0]['status'], 'unsupported_graphics_layout')
        self.assertEqual(helper.calls, 5)

    def test_missing_library_untrusted_reader_and_read_error(self):
        cpu, reference, trial = Memory(), display(), display()
        self.assertIsNone(configure_native_rgb565(SimpleNamespace(cpu=cpu, display=trial),
                                                   Path('missing-rgb565-test.dll')))
        if os.name == 'nt':
            self.assertIsNone(configure_native_rgb565(SimpleNamespace(cpu=cpu, display=trial),
                                                       Path('C:/Windows/System32/kernel32.dll')))
        helper = configure_native_rgb565(SimpleNamespace(cpu=cpu, display=trial), DLL.resolve())
        cpu.data[FRONT][0:2] = struct.pack('<H', KEY)
        # A foreign reader might yield mutable, shared memory: use Python.
        other = lambda address, size: cpu.mem_read(address, size)
        self.assertEqual(reference.capture_rgb(other, cpu.contains), trial.capture_rgb(other, cpu.contains))
        self.assertEqual(helper.calls, 0)
        class Impostor:
            def __eq__(self, _other):
                return True
            def __call__(self, address, size):
                return cpu.mem_read(address, size)
        reference._last_scanout = trial._last_scanout = None
        impostor = Impostor()
        self.assertEqual(reference.capture_rgb(impostor, cpu.contains), trial.capture_rgb(impostor, cpu.contains))
        self.assertEqual(helper.calls, 0)
        cpu.fail = FRONT
        reference._last_scanout = trial._last_scanout = None
        for d in (reference, trial):
            with self.assertRaisesRegex(OSError, 'synthetic read failure'):
                d.capture_rgb(cpu.mem_read, cpu.contains)

    def test_short_backdrop_uses_original_behavior(self):
        cpu, reference, trial = Memory(), display(), display()
        helper = configure_native_rgb565(SimpleNamespace(cpu=cpu, display=trial), DLL.resolve())
        for y in range(H):
            cpu.data[FRONT][3200 * y:3200 * y + 1600] = struct.pack('<H', KEY) * W
        for address in (FRONT, BACK):
            cpu.short = address
            outcomes = []
            for d in (reference, trial):
                d._last_scanout = None
                try:
                    outcomes.append(('ok', d.capture_rgb(cpu.mem_read, cpu.contains)))
                except Exception as error:
                    outcomes.append(('error', type(error), str(error)))
            self.assertEqual(outcomes[0], outcomes[1])
            self.assertEqual(helper.calls, 0)

    def test_nonowner_thread_falls_back_to_original(self):
        from threading import Thread
        cpu, reference, trial = Memory(), display(), display()
        cpu.data[FRONT][0:2] = struct.pack('<H', KEY)
        helper = configure_native_rgb565(SimpleNamespace(cpu=cpu, display=trial), DLL.resolve())
        results = []
        def capture():
            results.append((reference.capture_rgb(cpu.mem_read, cpu.contains),
                            trial.capture_rgb(cpu.mem_read, cpu.contains)))
        thread = Thread(target=capture)
        thread.start()
        thread.join()
        self.assertEqual(len(results), 1)
        self.assertEqual(*results[0])
        self.assertEqual(helper.calls, 0)

    def test_snapshot_cache_audit_uses_independent_python_compositor(self):
        from unicorn import UC_ARCH_ARM, UC_MODE_ARM, Uc
        from oasis_perf_snapshot import SnapshotReader
        cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        cpu.mem_map(FRONT, 0x1000)
        cpu.mem_map(BACK, 0x1000)
        width, height = 4, 2
        geometry = (height - 1) << 16 | (width - 1)
        cpu.mem_write(FRONT, struct.pack('<8H', KEY, 0xf800, KEY, 0xf800, KEY, 0xf800, KEY, 0xf800))
        cpu.mem_write(BACK, struct.pack('<H', 0x001f) * 8)
        d = LcdDisplay()
        d.active = (FRONT, 0, geometry, 0x0d, 1, 1)
        d.video = (BACK, 0, geometry, 0x0d, 1, 1)
        d.color_key = KEY
        d._snapshot_reader = SnapshotReader(cpu, audit=True)
        helper = configure_native_rgb565(SimpleNamespace(cpu=cpu, display=d), DLL.resolve())
        contains = lambda address, size: address in (FRONT, BACK) and size <= 0x1000
        first = d.capture_rgb(cpu.mem_read, contains)
        self.assertEqual(helper.calls, 1)
        self.assertEqual(d._snapshot_reader.compared, 1)
        self.assertEqual(d.capture_rgb(cpu.mem_read, contains), first)
        self.assertEqual(helper.calls, 1)
        self.assertEqual(d._snapshot_reader.compared, 2)
        cpu.mem_write(BACK, b'\xe0\x07')
        self.assertNotEqual(d.capture_rgb(cpu.mem_read, contains), first)
        self.assertEqual(helper.calls, 2)
        self.assertEqual(d._snapshot_reader.compared, 3)
        class Impostor:
            def __eq__(self, _other):
                return True
            def __call__(self, address, size):
                if address == FRONT:
                    return bytearray(b'\x00\xf8' * 8)
                return cpu.mem_read(address, size)
        before = d._snapshot_reader.compared
        result = d.capture_rgb(Impostor(), contains)
        self.assertEqual(result[1][-24:], b'\xff\x00\x00' * 8)
        self.assertEqual(helper.calls, 2)
        self.assertEqual(d._snapshot_reader.compared, before)


if __name__ == '__main__':
    unittest.main()
