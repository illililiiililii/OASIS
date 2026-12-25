from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from oasis67_gap import measure


class Trial(unittest.TestCase):
    def test_video_tls_silence(self):
        rows = [
            (1, 0, 1, 3, 0),
            (4, 0, 68, 3, 0),
            (5, 0, 76, 1, 0),
            (6, 0, 1, 4, 0),
            (12, 0, 68, 3, 0),
            (13, 0, 1, 3, 0),
        ]
        for subset, label in [
            (rows, "between"),
            (rows[:1] + rows[2:], "before"),
            (rows[:4] + rows[-1:], "after"),
            (rows[::5], "no_mark"),
        ]:
            self.assertEqual(measure(subset)["video_tls_silence"]["position"], label)
        self.assertEqual(
            measure(rows)["video_tls_silence"],
            dict(position="between", ms=8e-6, music=1, usb_returns=1),
        )

    def test_bounds(self):
        rows = [
            (0, 0, 78, 4, 0),
            (2, 0, 1, 3, 0),
            (3, 0, 92, 3, 0),
            (5, 0, 79, 4, 0),
            (7, 0, 1, 3, 0),
            (9, 0, 93, 3, 0),
        ]
        r = measure(rows)
        self.assertEqual(
            (r["aac_ms"], r["dsp_ms"], r["aac_dsp_ms"]), (3e-6, 4e-6, 2e-6)
        )
        self.assertIsNone(measure([r for r in rows if r[2] < 92])["dsp_ms"])
        for bad in [
            rows[:-1],
            rows[1:],
            rows[:3] + rows[2:],
            rows + [(10, 0, 94, 3, 0)],
        ]:
            with self.assertRaises(ValueError):
                measure(bad)

    def test_fm_after_numbered_rear(self):
        from oasis49_live import Controls
        with TemporaryDirectory() as folder:
            c = Controls(Path(folder) / 'controls')
            m = SimpleNamespace(sync67=True, authenticated=True, verified=14, aa57_count=10,
                                phase57='back', reason=None, camera57={3,4}, manual_rear72=False,
                                args=SimpleNamespace(interruptions=False,stage64='late71'),
                                unresolved57=0, clock_ticks=lambda: 5, rear_camera=SimpleNamespace(started=None),
                                source57=Mock(),record=Mock())
            def attempt():
                c.last=0
                (c.path/'input').write_text('fm-cycle')
                c.poll(m)
            for key,value in [('verified',13),('camera57',{3}),('manual_rear72',True),
                              ('unresolved57',1),('notarget61',True),('pending74',0),
                              ('rear_camera',SimpleNamespace(started=1)),('reason','stop')]:
                old=vars(m).copy()
                setattr(m,key,value)
                attempt()
                m.source57.assert_not_called()
                vars(m).clear()
                vars(m).update(old)
            self.assertEqual(m.record.call_count,8)
            attempt()
            m.source57.assert_called_once_with(False)
            self.assertEqual(m.aa57_count,14)

    def test_manual_fm(self):
        from oasis49_live import Controls
        from oasis57_guest import Interruptions

        with TemporaryDirectory() as folder:
            c = Controls(Path(folder) / "controls")
            m = SimpleNamespace(
                sync67=True,
                authenticated=True,
                verified=3,
                phase57="aa",
                reason=None,
                args=SimpleNamespace(interruptions=False),
                unresolved57=0,
                clock_ticks=lambda: 5,
                rear_camera=SimpleNamespace(started=1),
                micom=Mock(),
                record=Mock(),
            )
            m.source57 = Interruptions.source57.__get__(m)
            m.deadline57_source = Interruptions.deadline57_source.__get__(m)
            for active, expected in [(1, 0), (None, 2), (None, 2)]:
                c.last = 0
                m.rear_camera.started = active
                (c.path / "input").write_text("fm-cycle")
                c.poll(m)
                self.assertEqual(m.micom.panel_source.call_count, expected)
            self.assertEqual((m.phase57, m.until57), ("fm", 5 + 4 * 32768))
            self.assertFalse(m.fm_verified57)
