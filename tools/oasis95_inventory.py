"""One outstanding, read-only USB inventory on an already configured PC52 link."""
from concurrent.futures import ThreadPoolExecutor, wait
from threading import get_ident
from oasis92_relink import PORTS


class Inventory:
    def __init__(self, phone, report=None):
        if phone.inventory_worker is not None or phone.requested_port not in PORTS:
            raise ValueError('dedicated PC52 phone required')
        self.phone = phone
        self.owner = get_ident()
        self.report = report
        self.issued = self.completed = self.joined = self.discarded = self.failed = 0
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='oasis-inventory')
        self.task = None
        self.link = self.device = None
        phone.inventory_worker = self

    def check(self):
        if get_ident() != self.owner or self.phone.inventory_worker is not self:
            raise RuntimeError('USB inventory belongs to the CE thread')

    @property
    def pending(self):
        return self.task is not None

    def ready(self):
        return self.task.done()

    def start(self):
        self.check()
        if self.pending:
            raise RuntimeError('inventory already pending')
        p = self.phone
        device = p.device
        if (p.closed or device is None or not p.config or not p.controller.connected or
                p.requested_port not in PORTS or p.port != p.requested_port or device.port != p.port or not p.seen_samsung or
                (device.vendor, device.product) != (0x18d1, 0x2d01) or device.mass_storage or
                getattr(p.link, 'transport', None) != 'winusb-direct' or
                p.version_deadline is not None or p.recovery_candidate is not None or
                p.switch_requested is not None or p.retiring_handles is not None):
            return False
        self.task = self.pool.submit(p.backend.read_inventory)
        self.issued += 1
        self.link, self.device = p.link, device
        return True

    def finish(self):
        self.check()
        if not self.pending:
            raise RuntimeError('no USB scan to finish')
        p = self.phone
        try:
            if not self.task.done():
                self.joined += 1
            rows = self.task.result()
            if self.link is not p.link or self.device is not p.device or p.closed:
                raise RuntimeError('stale USB inventory')
            # Apply the very same port, ID, storage and multiplicity checks
            # on the owner thread. Never use a scan result for opening.
            devices = p.checked_inventory(p.backend.publish_inventory(rows))
        except Exception:
            self.failed += 1
            raise
        finally:
            self.task = self.link = self.device = None

        self.completed += 1
        if self.report and (self.completed == 1 or self.completed % 120 == 0):
            self.record()
        return devices

    def record(self):
        try:
            self.report('scan95', self.issued, self.completed, self.joined, self.discarded, self.failed)
        except OSError:
            # A closed metrics pipe must never prevent a detach decision.
            self.report = None

    def discard(self):
        self.check()
        if self.pending:
            if not self.task.cancel():
                wait((self.task,))
            self.discarded += 1
            self.task = self.link = self.device = None

    def close(self):
        self.check()
        self.discard()
        self.pool.shutdown(wait=True, cancel_futures=True)
        self.phone.inventory_worker = None
        if self.report:
            self.record()
