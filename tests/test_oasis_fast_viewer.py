"""Verify the opt-in wrapper without starting a guest or desktop window."""
import unittest
from unittest.mock import Mock, patch

import oasis_fast_viewer as fast


class TestFastViewer(unittest.TestCase):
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
