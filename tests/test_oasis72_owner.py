import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from oasis58_live import Fusion


class ManualRear(unittest.TestCase):
    def machine(self):
        from gd13my_camera import CameraIsp
        camera = CameraIsp()
        camera.frames = 17
        return SimpleNamespace(
            clock_ticks=lambda: 1, starts=1, irq_counts={},
            display=SimpleNamespace(uyvy=[]), contains_ram=Mock(),
            phase57="aa",
            verified=11,
            args=SimpleNamespace(stage64="late71", interruptions=False),
            rear_camera=camera,
            record=Mock(),
            deadline57_source=Mock(),
            stop_trial=Mock(),
        )

    def test_requires_two_distinct_numbers_and_preserves_aa_count(self):
        for numbers in ([], [19, 19], [20, 22]):
            m = self.machine()
            Fusion.observe_rear72(m, True)
            self.assertEqual((m.phase57, m.first_cam57, m.aa57_count), ("rear", 17, 11))
            m.deadline57_source.assert_called_once()
            m.camera57.update(numbers)
            Fusion.observe_rear72(m, False)
            self.assertEqual((m.phase57, m.verified), ("back", 11))
            self.assertEqual(m.stop_trial.called, len(set(numbers)) < 2)

    def test_never_claims_fm_or_automatic_cycle(self):
        for phase, auto in (("fm", False), ("aa", True)):
            m = self.machine()
            m.phase57 = phase
            m.args.interruptions = auto
            Fusion.observe_rear72(m, True)
            m.deadline57_source.assert_not_called()
            self.assertEqual(m.phase57, phase)


class Stopped(unittest.TestCase):
    def machine(self):
        from oasis64_stages import Stages
        from oasis72_owner import attach

        trace = Stages(
            SimpleNamespace(note=Mock(), clock=lambda: 50, stats={"music_data": 0})
        )
        for k, c, s in [
            (1, 32769, 6),
            (1, 1, 30),
            (2, 32772, 0),
            (1, 0, 500),
            (1, 32770, 2),
            (102, 1, 0),
        ]:
            trace.add(k, 3, c, s)
        pic = dict(
            seq=2,
            submit=60,
            reply=70,
            irq_ack=80,
            released=90,
            fenced=True,
            outside=0,
            status=0,
            missing=0,
            size=500,
            consumed=500,
        )
        surface = SimpleNamespace(
            retired=2, active=False, pending=False, published=None
        )
        run = SimpleNamespace(
            args=SimpleNamespace(stages64=trace),
            observed=1,
            mode58="dsp",
            options=SimpleNamespace(pictures=[{}, pic], surface=surface),
            stream_base=0,
            previous_ack_tick=42,
            clock_ticks=lambda: 100,
            authenticated=True,
            reason=None,
            starts=1,
            record=Mock(),
            verified=1,
            acks=1,
        )
        attach(run)
        return run

    def test_final_debt_requires_release_and_complete_irqs(self):
        from oasis72_owner import account_stop

        for key in (None, "released", "unresolved57", "sent72", "received", "authenticated"):
            run = self.machine()
            run.sent72 = run.acks
            run.unresolved57 = 0
            run.released = True
            run.received = run.acknowledged = 3
            if key:
                setattr(run, key, int(not getattr(run, key)))
            for _ in range(2):
                account_stop(run, final=True)
            self.assertEqual(run.observed, 1 if key else 2)
            self.assertEqual((run.verified, run.acks), (1, 1))
            self.assertEqual(run.record.call_count, 0 if key else 1)

    def test_retirement_does_not_create_ack_or_lcd(self):
        run = self.machine()
        run.args.stages64.add(1, 3, 32769, 6)
        self.assertEqual((run.observed, run.verified, run.acks), (2, 1, 1))
        run.record.assert_called_once()

    def test_reject_incomplete_or_ambiguous(self):
        for key in (
            "pending",
            "missing",
            "fenced",
            "released",
            "consumed",
            "seq",
            "closed",
            "dropped",
            "start",
            "stop",
        ):
            run = self.machine()
            trace = run.args.stages64
            if key == "pending":
                run.options.surface.pending = True
            elif key == "closed":
                trace.add(1, 3, 9, 0)
            elif key == "dropped":
                trace.dropped = 1
            elif key == "start":
                run.starts += 1
            elif key == "stop":
                from oasis64_stages import ROW

                trace.used -= ROW.size
            else:
                run.options.pictures[-1][key] = int(key == "missing")
            trace.add(1, 3, 32769, 6)
            self.assertEqual(run.observed, 1, key)
            run.record.assert_not_called()

    def test_stopped_job_after_send_before_uart_poll(self):
        from oasis72_owner import stopped_picture

        run = self.machine()
        run.options.pictures[0] = dict(released=47)
        run.sent72 = run.acks
        run.current_send72 = 50
        run.previous_ack_tick = 62
        self.assertIs(stopped_picture(run), run.options.pictures[-1])
        run.current_send72 = 46
        self.assertIsNone(stopped_picture(run))
        run.current_send72 = 51  # Not the trace's actual last send.
        self.assertIsNone(stopped_picture(run))
        run.current_send72 = 50
        run.sent72 += 1
        self.assertIsNone(stopped_picture(run))

    def test_success_tick_not_poll_tick(self):
        from oasis72_owner import ack_boundary

        run = self.machine()
        run.options.pictures[0] = dict(released=18383546)
        run.sent72 = 2
        run.previous_send72 = 18383569
        run.current_send72 = 18386879
        run.previous_ack_tick = 18383613
        self.assertEqual(ack_boundary(run), 18383569)
        run.sent72 += 1
        self.assertEqual(ack_boundary(run), 18383613)
        run.sent72 -= 1
        run.previous_send72 = 18383545
        self.assertEqual(ack_boundary(run), 18383613)
