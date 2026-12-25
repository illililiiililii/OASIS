"""SPRZ278F observations at the C64x+ peripheral bus, never a wake or DMA proof."""
from collections import Counter
from oasis_qdma24 import ICR, IPR

QUEUE = {0x01c00240 + 4*i: f'dma{i}' for i in range(8)}
QUEUE.update({0x01c00260: 'qdma', 0x01c00280: 'tc', 0x01c00284: 'priority'})
MAIL = 0x48094108


class Observer:
    def __init__(self, path=None):
        self.lib = None
        if path:
            import ctypes as ct
            from hashlib import sha256
            if sha256(path.read_bytes()).hexdigest() == '9ceaab12c1ecd12c818a514d96152bd11d781640c69134563236121eef4eeda0':
                self.lib = ct.CDLL(str(path.resolve()))
                self.lib.oasis80_read.argtypes = [ct.c_uint]
                self.lib.oasis80_read.restype = ct.c_uint64
                self.lib.oasis80_reset.restype = None
                self.lib.oasis80_reset()
        self.pending = set()
        self.operations = Counter()
        self.settings = {}
        self.queues = Counter()

    def observe(self, addr, width, value, pc):
        if width != 4:
            return
        read = value is None
        if addr in QUEUE:
            name = QUEUE[addr]
            if not read:
                self.settings[name] = value
            self.operations[f'{name}/{"read" if read else hex(value)}/{pc:#x}'] += 1
        elif addr in (MAIL, ICR, IPR):
            self.operations[f'{addr:#x}/{"read" if read else "write"}/{pc:#x}'] += 1
            if addr == MAIL:
                if read and addr in self.pending:
                    self.pending.remove(addr)
                    self.operations['read_after_mail_clear'] += 1
                elif not read and value:
                    if addr in self.pending:
                        self.operations['reclear_without_read'] += 1
                    self.pending.add(addr)
        elif not read and addr in range(0x01c0481c, 0x01c04880, 32):
            ch = (addr - 0x01c0481c)//32
            bits = self.settings.get('qdma')
            q = 'unknown' if bits is None else str((bits >> (4*ch)) & 7)
            self.queues[f'ch{ch}/q{q}'] += 1
        elif addr == 0x48094044 and not read:
            self.operations['tx_before_mail_read' if MAIL in self.pending else 'tx'] += 1

    def result(self):
        names = ('loads', 'paired', 't1_false_t2_true', 'same_line', 'first_t1', 'first_t2', 'ambiguous')
        loads = {name: self.lib.oasis80_read(i) for i, name in enumerate(names)} if self.lib else None
        return dict(loads=loads, ops=dict(self.operations), last_written=self.settings.copy(),
                    triggers=dict(self.queues), unread_clear=MAIL in self.pending)
