"""USB handover boundaries using local doubles. Never access a real phone."""
from contextlib import ExitStack
from queue import SimpleQueue
from threading import Event
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from gd13my_musb import HostMusb
from oasis92_standby import Standby


class StandbyTest(TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.queue, self.stop = SimpleQueue(), Event()
        self.connect = self.stack.enter_context(patch('oasis92_standby.connect'))
        self.receiver = self.stack.enter_context(patch('oasis92_standby.receive_bt91'))
        self.port = Standby(self.stack,self.queue,self.stop)
        key,self.ask = self.queue.get_nowait()
        self.assertEqual(key,'standby')

    def test_ce_requests_do_not_take_the_phone(self):
        for _ in range(3):
            self.port.reconnect()
            self.assertFalse(self.port.poll())
            self.port.reset()
        self.assertFalse(self.port.controller.connected)
        self.assertIsNone(self.port.take_projection_link())
        self.ask()
        self.stop.set()
        self.assertFalse(self.port.poll())
        self.connect.assert_not_called()
        self.receiver.assert_not_called()

    def test_retry_requires_a_new_manual_request(self):
        release = Mock()
        def busy(stack,queue):
            stack.callback(release)
            raise ValueError('busy')
        self.connect.side_effect = busy
        self.ask()
        self.assertFalse(self.port.poll())
        release.assert_called_once_with()
        self.assertFalse(self.port.poll())
        self.connect.assert_called_once()
        self.receiver.assert_not_called()
        self.assertIsNone(self.port.phone)
        self.assertIs(self.port.controller.transport,self.port)

    def test_pending_bus_and_handover(self):
        fake = SimpleNamespace(poll=Mock(return_value=False),shutdown=Mock(),reconnect=Mock())
        fake.controller = HostMusb(fake)
        def acquire(stack,queue):
            stack.callback(fake.shutdown)
            return fake
        release = self.port.restore_cores = Mock()
        self.connect.side_effect = acquire
        bus = self.port.controller
        bus.packed_irq89 = True
        bus.dma_requests.add(1)
        self.ask()
        self.assertFalse(self.port.poll())
        self.connect.assert_not_called()
        bus.dma_requests.clear()
        self.assertFalse(self.port.poll())
        release.assert_not_called()
        self.ask()
        self.ask()
        self.assertTrue(self.port.poll())
        self.assertIs(fake.controller,bus)
        self.assertIs(bus.transport,fake)
        self.assertTrue(bus.packed_irq89)
        self.receiver.assert_called_once_with(self.queue,guarded=True)
        release.assert_called_once_with()
        self.port.poll()
        fake.poll.assert_called_once()
        fake.reconnect.assert_not_called()
        self.port.reconnect()
        fake.reconnect.assert_called_once()
        self.connect.assert_called_once()
        self.stack.close()
        fake.shutdown.assert_called_once()

class Idle(TestCase):
    def test_before_ready_or_after_claim_never_wait(self):
        from oasis92_standby import IdleWait
        pacer = IdleWait(32768)
        guest = SimpleNamespace(navigation_ready=False, closing=Event(), phone_port=SimpleNamespace(phone=None),
                                usb_clock_units=64000000, clock_ticks=Mock())
        pacer.after_poll(guest)
        guest.navigation_ready = True
        guest.phone_port.phone = Mock()
        pacer.after_poll(guest)
        guest.phone_port.phone = None
        guest.usb_clock_units = None
        pacer.after_poll(guest)
        guest.usb_clock_units = 64000000
        guest.closing.set()
        pacer.after_poll(guest)
        guest.clock_ticks.assert_not_called()

    def test_faster_than_wall_only_no_catch_up(self):
        from oasis92_standby import IdleWait
        pacer = IdleWait(32768)
        self.assertEqual(pacer.delay(1,0,False),0)
        self.assertEqual(pacer.delay(12,10,False),0)
        self.assertEqual(pacer.delay(13,20,False),0)
        self.assertAlmostEqual(pacer.delay(13.002,276,False),256/32768-.002)
        self.assertEqual(pacer.delay(13.502,532,False),0)
        self.assertAlmostEqual(pacer.delay(13.504,788,False),256/32768-.002)
        self.assertLessEqual(pacer.delay(13.505,3788,False),.008)
        self.assertEqual(pacer.delay(13.51,13788,False),0)
        self.assertEqual(pacer.delay(13.52,0,False),0)
        self.assertEqual(pacer.delay(13.53,256,True),0)
        self.assertEqual(pacer.delay(23,280,False),0)

    def test_queued_touch_and_micom_do_not_wait(self):
        from oasis92_standby import IdleWait
        pacer = IdleWait(32768)
        guest = SimpleNamespace(navigation_ready=True, closing=Event(),
                                phone_port=SimpleNamespace(phone=None,request=Event()),
                                usb_clock_units=64000000, clock_ticks=Mock(return_value=256),
                                controls=SimpleQueue(),pointer=SimpleQueue(),menu_button=Event(),
                                menu_sent=None, held_contact=None, last_frame=bytes(1), rear_camera=None,
                                touch=SimpleNamespace(pending=None))
        pacer.frame = guest.last_frame
        with patch.object(pacer.activity,'wait') as sleep:
            for thing in (guest.controls,guest.pointer):
                pacer.active_until = pacer.tick = 0
                pacer.deadline = float('inf')
                thing.put(1)
                pacer.after_poll(guest)
                self.assertEqual(thing.get_nowait(),1)
                self.assertIsNone(pacer.tick)
            sleep.assert_not_called()
        with patch.object(pacer.activity,'wait') as sleep:
            for name, value in [('menu_sent',0), ('held_contact',(10,20,True)),
                                ('rear_camera',SimpleNamespace(started=0)), ('last_frame',bytes(2))]:
                pacer.active_until = pacer.tick = 0
                pacer.deadline = float('inf')
                with patch.object(guest,name,value):
                    pacer.after_poll(guest)
                self.assertIsNone(pacer.tick)
            sleep.assert_not_called()
            pacer.frame = guest.last_frame
            pacer.active_until = pacer.tick = 0
            pacer.deadline = float('inf')
            pacer.after_poll(guest)
            sleep.assert_called_once()
            self.assertLessEqual(sleep.call_args.args[0],.008)

    def test_private_wait_cleanup_and_wake(self):
        from threading import Thread
        from oasis92_idle import Wake
        wake = Wake()
        wake.set()
        self.assertTrue(wake.is_set())
        with wake:
            self.assertTrue(wake.wait(.001))
            wake.clear()
            if wake.handles:
                for duration in (0,-.001,.009):
                    with self.assertRaises(ValueError):
                        wake.wait(duration)
                self.assertFalse(wake.wait(.001))
                t = Thread(target=wake.set)
                t.start()
                t.join()
                self.assertTrue(wake.wait(.008))
                wake.clear()
                self.assertFalse(wake.wait(.001))
            with self.assertRaises(RuntimeError):
                with wake:
                    pass
        self.assertIsNone(wake.handles)
        self.assertIsNone(wake.owner)
        wake.set()
        self.assertTrue(wake.is_set())

    def test_no_timer_support_stays_unpaced(self):
        from oasis92_idle import Wake
        with patch('ctypes.WinDLL',create=True,side_effect=OSError('unsupported')):
            with Wake() as wake:
                self.assertIsNone(wake.handles)
                self.assertFalse(wake.wait(.008))
