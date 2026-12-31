"""Compare isolated packaging sources with the previously exercised ARM runs."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import shutil
import unittest

import oasis_a011_receiver as kit
from check_a011_moves import select,ce
from check_a011_merged import guard


class Composition(unittest.TestCase):
    def tree(self):
        scratch=TemporaryDirectory(prefix='receiver188-')
        self.addCleanup(scratch.cleanup)
        work=Path(scratch.name).resolve(strict=True)
        for item in kit.PINS:
            path=work/'src/ce'/item
            path.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(kit.ROOT/'src/ce'/item,path)
        return work

    @staticmethod
    def state(work):
        return {k:(work/'src/ce'/k).read_bytes() for k in kit.PINS}

    def test_only_exercised_changes(self):
        work=self.tree()
        control=self.tree()
        with patch.object(ce,'ROOT',control):
            select(guard(lambda:None))()
        changes=kit.prepare(work)
        self.assertEqual(self.state(work),self.state(control))
        self.assertEqual(set(changes),{kit.VIDEO,kit.WINDOW,kit.UNIT})
        for k,v in changes.items():
            self.assertNotEqual(v,kit.PINS[k])
        with self.assertRaises(ValueError):
            kit.prepare(work)
        self.assertEqual(self.state(work),self.state(control))

    def test_exact_last_window_composition(self):
        from check_a011_late_touch import place_pump
        work=self.tree()
        control=self.tree()
        with patch.object(ce,'ROOT',control):
            select(place_pump(guard(lambda:None),before=True,limited=True,last_window=True))()
        kit.prepare(work,r8=True)
        self.assertEqual(self.state(work),self.state(control))
        with self.assertRaises(ValueError):
            kit.last_window(self.state(work)[kit.UNIT])

    def test_partial_profiles_never_start(self):
        from check188_worker import _build
        with self.assertRaisesRegex(ValueError,"complete"):
            _build({},True,True,True,True,False,None,handoff=True,r8=True)
        for index in range(6):
            options=[True,True,True,True,False,True]
            options[index]=not options[index]
            with self.subTest(option=index),self.assertRaisesRegex(ValueError,'complete'):
                _build({},*options[:-1],None,handoff=options[-1],r7=True)

    def test_drift_and_wrong_directory(self):
        with self.assertRaises(ValueError):
            kit.prepare(kit.ROOT)
        for item in kit.PINS:
            with self.subTest(item=item):
                work=self.tree()
                path=work/'src/ce'/item
                path.write_bytes(path.read_bytes()+b'\n')
                before=self.state(work)
                with self.assertRaises(ValueError):
                    kit.prepare(work)
                self.assertEqual(self.state(work),before)

    def test_shared_file_rejected_before_writes(self):
        work=self.tree()
        path=work/'src/ce'/kit.WINDOW
        (work/'copy.cpp').hardlink_to(path)
        before=self.state(work)
        with self.assertRaisesRegex(ValueError,'unlinked'):
            kit.prepare(work)
        self.assertEqual(self.state(work),before)
