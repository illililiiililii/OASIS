"""Probe process identification; this does not start or stop a guest."""
import unittest

from oasis_guest_guard import known_guest_candidate


class GuestGuard(unittest.TestCase):
    def test_known_viewer_and_phase_wrappers(self):
        for name, args in (
            ('pythonw.exe', ['pythonw.exe', 'D:/workspace/oasis26/observe-phases-26.py']),
            ('PYTHON.EXE', ['python.exe', 'C:/repo/tools/VIEW_GD13MY.PY']),
            ('python.exe', ['python.exe', 'tools/oasis_perf_boot.py']),
        ):
            with self.subTest(args=args):
                self.assertTrue(known_guest_candidate(name, args))

    def test_unrelated_processes_and_absent_fields(self):
        for name, args in ((None, None), ('python.exe', None),
                           ('python.exe', ['python', 'tests/test_gd13my_viewer.py']),
                           ('editor.exe', ['view_gd13my.py'])):
            with self.subTest(args=args):
                self.assertFalse(known_guest_candidate(name, args))
