"""Start a second volatile desktop without enumerating or taking a live USB device."""
from contextlib import ExitStack
from threading import Event, get_ident

from gd13my_musb import HostMusb
from oasis92_relink import PORTS
from oasis90_fast import connect, metric, receive_bt91


class Standby:
    start_bt = True
    def __init__(self, stack, messages, closing):
        self.thread = get_ident()
        self.stack, self.messages, self.closing = stack, messages, closing
        self.request = Event()
        self.restore_cores = None
        self.parallel_inventory = False
        self.rejoin_inventory = False
        self.owned_worker = None
        self.phone = None
        self.parked = None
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

    def park(self):
        """Explicit post-session release. The desktop still owns BT and phone.lock."""
        if self.thread != get_ident() or self.closing.is_set() or self.phone is None:
            return False
        bus,phone = self.controller,self.phone
        # Do not wait for, discard or apply an outstanding inventory on a
        # handback click. Even a completed scan must first be consumed by poll.
        worker=self.owned_worker
        if self.parallel_inventory:
            if (not self.rejoin_inventory or worker is None or worker.phone is not phone
                    or phone.inventory_worker is not worker or worker.owner!=self.thread or worker.pending):
                return False
        elif worker is not None or getattr(phone,'inventory_worker',None) is not None:
            return False
        if (self.parked is not None or phone.controller is not bus
                or bus.transport is not phone or phone.closed or phone.requested_port not in PORTS
                or phone.retiring_handles is not None or phone.version_deadline is not None
                or bus.setup is not None or bus.pending_reads or bus.dma_requests):
            return False
        owner=phone.desktop_owner
        if not owner.gate.acquire(blocking=False):
            return False
        try:
            if not owner.active or owner.parked or self.closing.is_set():
                return False
            owner.devices.close()
            if (getattr(phone,'inventory_worker',None) is not None
                    or not phone.closed or bus.connected or phone.link is not None or phone.raw is not None
                    or phone.device is not None or phone.bulk_reader is not None
                    or phone.retiring_handles is not None or phone.bulk_input is not None):
                raise RuntimeError('USB handles not released')
            bus.transport,bus.session_changed=self,None
            self.request.clear()
            self.phone=self.owned_worker=None
            owner.parked=True
            self.parked=owner
        finally:
            owner.gate.release()
        metric('phone92','parked')
        self.messages.put(('parked95',owner))
        self.messages.put(('standby',self.request.set))
        return True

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
                if self.parked is None:
                    phone = connect(trial, self.messages)
                else:
                    from oasis90_fast import reclaim
                    phone = reclaim(trial,self.messages,self.parked)
            except ValueError as exc:
                self.messages.put(('usb', str(exc)))
                self.messages.put(('standby', self.request.set))
                metric('phone92', 'unavailable')
                return False
            if self.closing.is_set():
                return False
            if phone.controller.connected or phone.controller.transport is not phone:
                raise RuntimeError('unexpected phone state')
            reuse = self.parked is not None
            if self.parallel_inventory:
                from oasis95_inventory import Inventory
                # On first claim the outer stack owns the lock as well.
                # On reclaim only the new phone resources are in trial.
                # Close the pool before every phone.shutdown, even at exit.
                session=phone.desktop_owner.devices if self.rejoin_inventory and not reuse else trial
                worker=Inventory(phone,report=metric)
                session.callback(worker.close)
                if self.rejoin_inventory:
                    self.owned_worker=worker
                metric('scan95', 'armed')
            # Keep the live virtual controller, its IRQ and its DMA bindings.
            # Samsung remains the only owner for all physical operations.
            if reuse:
                self.parked.devices.enter_context(trial.pop_all())
                self.parked=None
            else:
                self.stack.enter_context(trial.pop_all())
            bus.session_changed = phone.controller.session_changed
            bus.transport = self.phone = phone
            phone.controller = bus
        if not reuse and self.restore_cores is not None:
            self.restore_cores()
        self.messages.put(('standby', None))
        metric('phone92', 'claimed')
        if not reuse and self.start_bt:
            receive_bt91(self.messages, guarded=True)
        return True

class IdleWait:
    """Let a ready, unused secondary desktop yield excess host CPU.

    Never advance guest time, touch the USB rate, skip a poll or accumulate a
    catch-up budget. UI activity interrupts the host wait directly.
    """
    def __init__(self, hz):
        from oasis92_idle import Wake
        self.hz = hz
        self.activity = Wake()
        self.active_until = self.tick = self.deadline = None
        self.frame = None

    def delay(self, now, tick, active):
        if active or self.active_until is None:
            self.active_until = now+12
            self.tick = self.deadline = None
            return 0
        if now < self.active_until:
            return 0
        if self.tick is None or not 0 <= tick-self.tick <= self.hz//10:
            self.tick, self.deadline = tick,now
            return 0
        self.deadline = min(now+.008,self.deadline+(tick-self.tick)/self.hz)
        self.tick = tick
        if self.deadline <= now:
            self.deadline = now
            return 0
        return min(.008,self.deadline-now)

    def after_poll(self, guest):
        from time import monotonic
        if (not guest.navigation_ready or guest.closing.is_set() or guest.phone_port.phone is not None
                or guest.usb_clock_units is None):
            self.tick = self.active_until = self.frame = None
            return
        # WindowedRun only replaces last_frame after a full byte comparison.
        changed = self.frame is not guest.last_frame
        self.frame = guest.last_frame
        active = (changed or self.frame is None or self.activity.is_set() or guest.phone_port.request.is_set()
                  or guest.menu_button.is_set() or guest.menu_sent is not None or not guest.controls.empty()
                  or guest.held_contact is not None or not guest.pointer.empty() or guest.touch.pending is not None
                  or (guest.rear_camera is not None and guest.rear_camera.started is not None))
        if active:
            self.activity.clear()
        delay = self.delay(monotonic(),guest.clock_ticks(),active)
        if delay > 0:
            self.activity.wait(delay)
