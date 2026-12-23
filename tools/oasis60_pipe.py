"""Optional PC AOA probe. One reader, bounded FIFO of whole host USB transactions."""
from collections import Counter, deque
from threading import Condition, Thread
from time import monotonic_ns

from gd13my_usb_pc import Timeout, TransportError, UsbTransferError, UsbTransferPending


class Lookahead:
    def __init__(self, phone, depth):
        if not 1 <= depth <= 256:
            raise ValueError('1..256 high-speed packets')
        self.phone, self.depth = phone, depth
        self.cv, self.q = Condition(), deque()
        self.metrics = Counter()
        self.worker = self.bound = None
        self.closing = False
        self.original = phone.read_bulk_packet
        phone.read_bulk_packet = self.read
        reset = phone.reset
        def reset60():
            self.stop()
            reset()
        phone.reset = reset60

    def stop(self):
        with self.cv:
            self.closing = True
            self.cv.notify_all()
        if self.worker is not None:
            self.worker.join()
        with self.cv:
            self.metrics['pending_at_close'] += len(self.q)
            self.q.clear()
            self.worker = self.bound = None
            self.closing = False

    def pump(self):
        link, address, size = self.bound
        while True:
            with self.cv:
                if not self.closing and len(self.q) == self.depth:
                    start = monotonic_ns()
                    self.cv.wait_for(lambda: self.closing or len(self.q)<self.depth)
                    self.metrics['full_us'] += (monotonic_ns()-start)//1000
                if self.closing:
                    return
            try:
                item = bytes(self.phone.backend.invoke(link.device.read,address,size,timeout=15))
                if len(item)>size:
                    raise UsbTransferError('oversized PC transaction')
            except Timeout:
                self.metrics['timeouts']+=1
                continue
            except Exception as exc:
                item=exc
            with self.cv:
                self.q.append((monotonic_ns(),item))
                self.metrics['peak']=max(self.metrics['peak'],len(self.q))
                self.cv.notify_all()
            if isinstance(item,Exception):
                return

    def read(self, link, address, size):
        if self.worker is None:
            # Do not start over an outstanding request or before version exchange.
            if self.phone.version_packet is None or self.phone.bulk_input is not None or size!=512:
                return self.original(link,address,size)
            self.bound=(link,address,size)
            self.worker=Thread(target=self.pump,name='oasis60-in')
            self.worker.start()
        if self.bound[0] is not link or self.bound[1:]!=(address,size):
            raise UsbTransferError('different endpoint while FIFO active')
        with self.cv:
            if not self.q:
                self.metrics['pending']+=1
                raise UsbTransferPending
            stamp,item=self.q.popleft()
            self.cv.notify_all()
        if isinstance(item,TransportError):
            self.phone.record_bulk('in',address,size,error=item)
            self.phone.transfer_failed('AOA PC IN',item,pending_on_timeout=True)
        if isinstance(item,Exception):
            raise item
        self.metrics['max_age_us']=max(self.metrics['max_age_us'],(monotonic_ns()-stamp)//1000)
        self.metrics['delivered']+=1
        self.metrics['bytes']+=len(item)
        self.phone.record_bulk('in',address,size,len(item))
        return item


class Fragments:
    """Track one open video message from public AAP headers, never inspect the body."""
    def __init__(self):
        self.metrics=Counter()
        self.last=None
        self.open=False

    def header(self,ch,flags):
        if ch!=3 or not flags&8:
            return
        t=monotonic_ns()
        first,last=bool(flags&1),bool(flags&2)
        s=self.metrics
        if self.last is not None:
            gap=(t-self.last)//1000
            if gap>s['us']:
                s['gap_header']=s['n']+1
                s['us'],s['was_open'],s['first'],s['last']=gap,int(self.open),int(first),int(last)
        self.last=t
        if first==self.open:
            s['invalid']+=1
        self.open=not last
        s['n']+=1
