"""Start a second volatile desktop without enumerating or taking a live USB device."""
from contextlib import ExitStack
from threading import Event, get_ident

from gd13my_musb import HostMusb
from oasis90_fast import connect, metric, receive_bt91


class Standby:
    def __init__(self, stack, messages, closing):
        self.thread = get_ident()
        self.stack, self.messages, self.closing = stack, messages, closing
        self.request = Event()
        self.restore_cores = None
        self.phone = None
        self.controller = HostMusb(self)
        self.messages.put(('standby', self.request.set))

    def reset(self):
        # Disconnected bus reset. No physical transport exists yet.
        if self.controller.connected or self.phone is not None:
            raise RuntimeError('stale USB standby')

    def reconnect(self):
        if self.phone is not None:
            return self.phone.reconnect()
        self.messages.put(('usb', '먼저 아래 폰 연결을 누른 뒤 AA를 시작하세요'))

    def take_projection_link(self):
        return self.phone.take_projection_link() if self.phone is not None else None

    def poll(self):
        if self.phone is not None:
            return self.phone.poll()
        if not self.request.is_set() or self.closing.is_set():
            return False
        if self.thread != get_ident():
            raise RuntimeError('USB request belongs to the guest thread')
        self.request.clear()
        bus = self.controller
        if (bus.connected or bus.transport is not self or bus.pending_reads or bus.dma_requests
                or bus.setup is not None):
            self.messages.put(('usb', '가상 USB 사용 중  ·  홈에서 다시 시도하세요'))
            self.messages.put(('standby', self.request.set))
            return False
        with ExitStack() as trial:
            try:
                # connect() acquires the original nonblocking desktop lock BEFORE
                # constructing Samsung and checking the enrolled normal-mode port.
                phone = connect(trial, self.messages)
            except ValueError as exc:
                self.messages.put(('usb', str(exc)))
                self.messages.put(('standby', self.request.set))
                metric('phone92', 'unavailable')
                return False
            if self.closing.is_set():
                return False
            if phone.controller.connected or phone.controller.transport is not phone:
                raise RuntimeError('unexpected phone state')
            # Keep the live virtual controller, its IRQ and its DMA bindings.
            # Samsung remains the only owner for all physical operations.
            self.stack.enter_context(trial.pop_all())
            bus.session_changed = phone.controller.session_changed
            bus.transport = self.phone = phone
            phone.controller = bus
        if self.restore_cores is not None:
            self.restore_cores()
        self.messages.put(('standby', None))
        metric('phone92', 'claimed')
        receive_bt91(self.messages, guarded=True)
        return True
