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
