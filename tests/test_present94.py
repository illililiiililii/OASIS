"""Windows UI transport and lifetime only. No phone, USB or sound access."""
from queue import Empty
from threading import Thread
import unittest


class PresentTest(unittest.TestCase):
    def test_latest_frame_position_and_late_sender(self):
        from oasis94_present import Present
        q=Present()
        try:
            q.put(('frame',0))
            q.put(('usb','waiting'))
            q.put(('frame',1))
            self.assertEqual(q.get_nowait(),('frame',1))
            self.assertEqual(q.get_nowait(),('usb','waiting'))
            self.assertRaises(Empty,q.get_nowait)
            self.assertEqual(q.report()[:2],(2,0))
            self.assertEqual(q.wait(1,q.event,0,0,0),0)
            self.assertEqual(q.wait(1,q.event,0,0,0),258)
        finally:
            q.close()
        q.close()
        q.put(('status','late'))
        self.assertEqual(q.report()[-1],0)

    def test_thread_boundary_with_shutdown(self):
        from oasis94_present import Present
        q=Present()
        finished=[]
        def sender():
            with self.assertRaises(RuntimeError):
                q.close()
            for n in range(500):
                q.put(('frame',n))
            finished.append(True)
        t=Thread(target=sender)
        t.start()
        q.close()
        t.join()
        self.assertEqual(finished,[True])
        self.assertEqual(q.get_nowait(),('frame',499))
        self.assertEqual(q.report()[-1],0)

    def test_slow_cycle_is_broken_down_without_a_frame_log(self):
        from oasis94_present import Present
        q=Present()
        try:
            q.cycle=(2,2.01,2.11,0,0)
            q.put(('frame',0))
            q.put(('frame',1))
            q.drew(0)
            q.mark(2.49)
            self.assertEqual(q.stall_report(),(0,0,0,0,0,0))
            q.mark(2.75)
            self.assertEqual(q.stall_report(),(1,10,100,640,2,1))
            q.cycle=(2.75,3.3,3.35,2,1)
            q.mark(3.4)
            self.assertEqual(q.stall_report(),(2,10,100,640,2,1))
        finally:
            q.close()

    def test_events_are_released(self):
        import ctypes as c
        from oasis94_present import Present
        def count():
            n=c.c_ulong()
            self.assertTrue(c.windll.kernel32.GetProcessHandleCount(c.c_void_p(-1),c.byref(n)))
            return n.value
        Present().close()
        first=count()
        for _ in range(125):
            q=Present()
            q.put(('usb','queued'))
            q.close()
        self.assertEqual(count(),first)
