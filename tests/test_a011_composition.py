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

    def test_guide_release_uses_the_unmodified_driver_checks(self):
        work=self.tree()
        kit.prepare(work,r8=True)
        raw=self.state(work)[kit.UNIT]
        changed=kit.returned_guide(raw)
        self.assertEqual(kit.digest(changed),'8c7fbac872490342a302936a9aa3b6f0a3a14c5c975e4a0a6b7feddfc86b0cb2')
        def predicate(source,name):
            body=source.split(b'static int '+name+b'(Projection *v)\n{\n')[1]
            return body.split(b'    }\n',1)[0]
        self.assertEqual(predicate(changed,b'guide_returnable191'),
                         predicate(raw,b'drain_guide191').replace(b'return 1;',b'return 0;'))
        self.assertEqual(self.state(work)[kit.UNIT],raw)
        for stale in (changed,raw+b' ',raw.replace(b'WHDR_DONE',b'WHDR_PREPARED')):
            with self.assertRaises(ValueError):
                kit.returned_guide(stale)

    def test_completed_guide_and_recovered_input_are_a_single_change(self):
        from check188_worker import _build
        control=self.tree()
        work=self.tree()
        before=self.state(work)
        with self.assertRaisesRegex(ValueError,'complete R8'):
            kit.prepare(work,r9=True)
        self.assertEqual(self.state(work),before)
        with self.assertRaisesRegex(ValueError,'complete R8'):
            _build({},True,True,True,True,False,None,handoff=True,r7=True,r9=True)
        kit.prepare(control,r8=True)
        expected=self.state(control)
        raw=expected[kit.UNIT]
        for stale in (raw,kit.returned_guide(raw)+b' ',before[kit.UNIT]):
            with self.assertRaises(ValueError):
                kit.recover_input(stale)
        expected[kit.UNIT]=kit.recover_input(kit.returned_guide(raw))
        self.assertEqual(kit.digest(expected[kit.UNIT]),'b6e1bf7a4aa724e02be0eeefa84f658504bab178164cd3076f889fe1470e1a77')
        self.assertEqual(kit.prepare(work,r8=True,r9=True)[kit.UNIT],kit.digest(expected[kit.UNIT]))
        self.assertEqual(self.state(work),expected)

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
