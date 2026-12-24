import unittest

from oasis68_planes import classify, lines


class Plane(unittest.TestCase):
    def test_fm_delta_is_local_and_does_not_clear_failure(self):
        from types import SimpleNamespace
        from unittest.mock import Mock

        from oasis68_planes import finish, fm_strip, strip_delta

        fm = bytes(1152000)
        pixels = bytearray(fm)
        for x, y in [(0, 122), (301, 123), (502, 172), (799, 173)]:
            pixels[(y * 800 + x) * 3 + 2] = 1
        trial = SimpleNamespace(
            rows68=lines(fm), pending68=[(16, lines(pixels))], unresolved57=1,
            fm_strips72={16: fm_strip(pixels)}, record=Mock(),
        )
        finish(trial, fm)
        self.assertEqual(trial.record.call_args.kwargs["band123_172_delta72"],
                         [301, 123, 502, 172])
        self.assertFalse(trial.fm_strips72)
        self.assertEqual(trial.unresolved57, 1)
        self.assertIsNone(fm_strip(fm[:-1]))
        self.assertEqual(strip_delta(fm_strip(fm), fm_strip(fm)), [])

    def test_observe_stock_only_between_ack_samples(self):
        from hashlib import sha256
        from types import SimpleNamespace
        from unittest.mock import Mock, patch
        from oasis68_planes import observe_fm73

        initial = bytes(1152000)
        final = bytearray(initial)
        final[(142*800+339)*3] = 255
        info = dict(width=800, height=480)
        t = SimpleNamespace(
            cpu=Mock(), contains_ram=Mock(), phase57="fm", fm_cycle67=True,
            clock_ticks=Mock(side_effect=[0, 1024, 2048, 3072]),
            display=Mock(), fm_body=lambda rgb: rgb == final,
            record=Mock(), unresolved57=1,
        )
        t.display.capture_rgb.side_effect = [
            (dict(info, uyvy_planes=1), initial), (info, final),
            (info, initial), (info, final),
        ]
        with patch("oasis68_planes.TRANSITION72", sha256(initial).hexdigest()):
            for _ in range(4):
                observe_fm73(t)
        self.assertEqual(t.record.call_count, 2)
        t.record.assert_called_with("stock-delta73", box=[339, 142, 339, 142])
        self.assertEqual(t.unresolved57, 1)
        self.assertIsNone(t.strip73)

    def test_fm_requires_independent_sample_and_complete_paint(self):
        from hashlib import sha256
        from types import SimpleNamespace
        from unittest.mock import patch
        import oasis68_planes as planes
        from oasis58_review import pictures61

        frame = bytes(1152000)
        digest = sha256(frame).hexdigest()
        t = SimpleNamespace(phase57="fm", fm_cycle67=True, notarget61=True,
                            rear_camera=SimpleNamespace(started=None))
        lcd = dict(lcd_rgb=digest, overlays=0)
        with patch.object(planes, "TRANSITION72", digest):
            self.assertFalse(planes.fm_paint73(t, lcd, frame))
            t.strip73 = planes.fm_strip(frame)
            self.assertTrue(planes.fm_paint73(t, lcd, frame))
            self.assertFalse(planes.fm_paint73(t, lcd, frame[:-1]+b"x"))
            self.assertFalse(planes.fm_paint73(t, dict(lcd, overlays=1), frame))
            t.rear_camera.started = 12
            self.assertFalse(planes.fm_paint73(t, lcd, frame))
            rows = [dict(event="start58", decoder="dsp"),
                    dict(event="fm-paint-transition", owner="fm", planes=0,
                         no_target72=True, lcd72=lcd, seq=1, pictures=1)]
            end = dict(event="end", pictures=1, retired=1)
            nav = dict(event="nav", fm=True, planes=0, unresolved=0)
            self.assertIn("unfinished FM paint", pictures61(rows+[end])["errors"])
            self.assertTrue(pictures61(rows+[dict(nav, fm=False), end])["errors"])
            result = pictures61(rows+[nav, end])
            self.assertFalse(result["errors"])
            self.assertEqual((result["visible"], result["transitions"]), (0, 1))

    def test_primary_route_requires_current_owner_and_same_start(self):
        from types import SimpleNamespace as N
        from oasis58_live import Fusion
        run = N(phase57="fm", fm_cycle67=True, rear_camera=N(started=None),
                notarget61=True, primary_epoch61=1, starts=1, primary61="a")
        match = Fusion.primary_handoff73
        self.assertTrue(match(run, "a", "a"))
        self.assertFalse(match(run, "b", "b"))
        self.assertFalse(match(run, "a", "b"))
        for override in (dict(phase57="rear"), dict(starts=2), dict(notarget61=False),
                         dict(fm_cycle67=False), dict(rear_camera=N(started=5))):
            self.assertFalse(match(N(**{**vars(run), **override}), "a", "a"))

    def test_no_target_fm_dispatch_cannot_count_visible_frame(self):
        from hashlib import sha256
        from types import SimpleNamespace as N
        from unittest.mock import Mock, patch
        from oasis58_live import Fusion

        class Guest(Fusion):
            def __init__(self):
                pass

        m = Guest()
        frame = b"z"*1152000
        m.primary61 = sha256(frame).hexdigest()
        m.phase57, m.fm_cycle67, m.notarget61 = "fm", True, True
        m.primary_epoch61 = m.starts = m.observed = m.acks = m.verified = 1
        m.previous_ack_tick, m.stream_base = 3, 0
        m.display = N(capture_rgb=lambda *args: ({}, frame))
        m.cpu, m.contains_ram, m.record = Mock(), Mock(), Mock()
        m.clock_ticks = lambda: 10
        m.rear_camera, m.uart = N(started=None), N(output=b"")
        m.rows68, m.pending68, m.fm_strips72 = [1], [], {}
        m.fm_body = lambda pixels: False
        m.authenticated, m.args = True, N(trace_primary61=True)
        pic = dict(submit=4, reply=5, irq_ack=6, released=7, seq=2, fenced=True,
                   status=0, missing=0, outside=False, size=8, consumed=8)
        m.options = N(pictures=[{}, pic])
        lcd = dict(visible=False, overlays=0, lcd_rgb=m.primary61)
        with patch("oasis58_live.screen", return_value=lcd):
            self.assertTrue(m.transition57())
        self.assertTrue(m.paint_pending73)
        self.assertEqual((m.acks, m.observed, m.verified), (2, 2, 1))
        self.assertEqual(m.record.call_args.args[0], "no-target61")

        m.phase57, m.args = 'dmb', N(trace_primary61=True, stage64='late71',
                                      dmb58=True, interruptions=True)
        m.previous_ack_tick, m.acks, m.observed = 3, 1, 1
        with patch("oasis58_live.screen", return_value=lcd):
            self.assertTrue(m.transition57())
        self.assertTrue(m.paint_dmb75)
        self.assertEqual(m.record.call_args.args[0], 'no-target61')
        self.assertEqual((m.acks, m.observed, m.verified), (2,2,1))

    def test_dmb_requires_confirmed_paint_after_hidden_base(self):
        from oasis58_review import pictures61
        rows = [dict(event='start58', decoder='dsp', stream=1, base=0),
                dict(event='primary61', primary='base', at_failure=False),
                dict(event='dmb'),
                dict(event='layers', primary='base', lcd='base', pictures=1, ticks=8),
                dict(event='no-target61', primary='base', pictures=1, seq=1,
                     owner='dmb', no_target=True, matches_start=True, ticks=8),
                dict(event='nav', dmb=True, planes=0, unresolved=0, geometry75=[]),
                dict(event='end', pictures=1, retired=1)]
        self.assertEqual(pictures61(rows)['errors'], [])
        for index, data in ((1, dict(primary='old')), (2, dict(event='fm')),
                            (3, dict(lcd='different')), (3, dict(ticks=7)), (4, dict(matches_start=False)),
                            (4, dict(no_target=False)), (5, dict(planes=1)),
                            (5, dict(dmb=False)), (5, dict(unresolved=1)), (5, dict(geometry75=[1]))):
            bad=rows.copy()
            bad[index]=dict(bad[index], **data)
            self.assertTrue(pictures61(bad)['errors'])
        self.assertTrue(pictures61(rows[:5]+rows[-1:])['errors'])

    def test_scaled_plane_is_diagnostic_only(self):
        from types import SimpleNamespace
        from oasis68_planes import overlay_geometry73

        dst, src = (479 << 16) + 799, (479 << 16) + 719
        regs = (4096, 0, dst, 23 | 32, 1, 1, src)
        d = SimpleNamespace(uyvy=[None, regs])
        self.assertEqual(overlay_geometry73(d, lambda p, n: False), [])
        self.assertEqual(overlay_geometry73(d, lambda p, n: True),
                         [dict(vid=2, pa=4096, dest=[0, 0, 800, 480],
                               source=[720, 480], stride=1440, span=691200)])

    def test_row_proof(self):
        prior = bytes(1152000)
        final = b"x" * 1152000
        mix = prior[: 2400 * 100] + b"y" * 2400 + final[2400 * 101 :]
        self.assertEqual(
            classify(lines(prior), lines(mix), lines(final)),
            {
                "shared": 0,
                "old": 25,
                "new": 379,
                "other": 1,
                "other_bands69": [[100, 100]],
            },
        )
        self.assertTrue(classify((), (), ())["unavailable"])

    def test_separate_unknown_regions(self):
        rows = [0] * 480
        for n in (74, 75, 76, 201, 479):
            rows[n] = 1
        self.assertEqual(
            classify([0] * 480, rows, [2] * 480)["other_bands69"],
            [[75, 76], [201, 201], [479, 479]],
        )

    def test_final_without_another_video_ack(self):
        from types import SimpleNamespace
        from unittest.mock import Mock

        from oasis68_planes import finish

        old = lines(bytes(1152000))
        trial = SimpleNamespace(
            rows68=old, pending68=[(13, old)], unresolved57=2, record=Mock()
        )
        for _ in range(2):
            finish(trial, b"x" * 1152000)
        trial.record.assert_called_once_with(
            "row-comparison68", seq=13, shared=0, old=405, new=0, other=0
        )
        self.assertEqual(trial.unresolved57, 2)
