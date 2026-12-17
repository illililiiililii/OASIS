"""Verify the opt-in wrapper without starting a guest or desktop window."""
import unittest
from unittest.mock import Mock, patch
from threading import get_ident
from types import SimpleNamespace

import oasis_fast_viewer as fast
import view_gd13my as viewer
from oasis_perf_snapshot import SnapshotReader


class TestFastViewer(unittest.TestCase):
    def test_snapshot_cache_uses_only_the_owned_cpu_reader(self):
        class Cpu:
            def mem_read(self, address, size):
                return bytes(size)

        class ExternalReader:
            def __eq__(self, _other):
                return True

            def __call__(self, address, size):
                return bytes([255]) * size

        # Exercise the dispatch without allocating an OS-specific snapshot.
        snapshot = SnapshotReader.__new__(SnapshotReader)
        snapshot.cpu = Cpu()
        snapshot.owner = get_ident()
        snapshot.audit = False
        display, contains = Mock(), Mock()
        foreign_reader = ExternalReader()
        snapshot.capture(display, foreign_reader, contains)
        chosen, _ = display._capture_rgb.call_args.args
        self.assertIs(chosen, foreign_reader)

        other_cpu_reader = Cpu().mem_read
        snapshot.capture(display, other_cpu_reader, contains)
        chosen, _ = display._capture_rgb.call_args.args
        self.assertIs(chosen, other_cpu_reader)

        snapshot.capture(display, snapshot.cpu.mem_read, contains)
        chosen, _ = display._capture_rgb.call_args.args
        self.assertIs(chosen, snapshot)

    def test_viewer_flag_installs_once_and_default_remains_unmodified(self):
        run = SimpleNamespace(display=SimpleNamespace())
        reader = object()
        with patch('oasis_perf_snapshot.install_snapshot_reader', return_value=reader) as install:
            self.assertIsNone(viewer.configure_fast_scanout(run, False))
            install.assert_not_called()
            self.assertIs(viewer.configure_fast_scanout(run, True), reader)
            install.assert_called_once_with(run)
            run.display._snapshot_reader = reader
            self.assertIs(viewer.configure_fast_scanout(run, True), reader)
            install.assert_called_once()

    def test_opt_in_is_scoped_and_initializes_original_first(self):
        class Window:
            def __init__(self, value):
                self.value = value

        original = Window.__init__
        reader = object()

        def launch():
            run = Window(7)
            self.assertEqual(run.value, 7)
            self.assertIs(run._oasis_snapshot_reader, reader)
            return 3

        with patch.object(fast.viewer, 'WindowedRun', Window), \
             patch.object(fast.viewer, 'main', side_effect=launch), \
             patch.object(fast, 'install_snapshot_reader', return_value=reader) as install:
            self.assertEqual(fast.main(), 3)
            self.assertIs(Window.__init__, original)
            install.assert_called_once()

    def test_viewer_failure_restores_original_initializer(self):
        class Window:
            pass

        original = Window.__init__
        with patch.object(fast.viewer, 'WindowedRun', Window), \
             patch.object(fast.viewer, 'main', side_effect=RuntimeError('failed')):
            with self.assertRaises(RuntimeError):
                fast.main()
            self.assertIs(Window.__init__, original)


if __name__ == '__main__':
    unittest.main()
