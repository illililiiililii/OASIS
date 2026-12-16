"""PC-only .061 register audit. Optional delayed visibility of real QDMA copies.

Data is copied before the pending bit is visible. Reads never invent a bit.
This is a wait-loop sensitivity experiment, not an EDMA timing model.
"""
from collections import Counter

IPR = 0x01c02268
ICR = 0x01c02270
CACHE = frozenset((0x01844000, 0x01844004, 0x01844010, 0x01844014,
                   0x01844018, 0x0184401c, 0x01845004))


class Audit:
    def __init__(self, hold_reads=0):
        if not 0 <= hold_reads <= 16:
            raise ValueError('invalid QDMA observation delay')
        self.delay = hold_reads
        self.remaining = [0]*4
        self.logs = []
        self.start(None)

    def start(self, cmd):
        self.tag = cmd
        self.counts = Counter()
        self.sites = Counter()
        self.channels = [Counter() for _ in range(4)]

    def transfer(self, channel, before, size):
        row = self.channels[channel]
        row['transfers'] += 1
        row['bytes'] += size
        if before & (1 << channel):
            row['already_pending'] += 1
        else:
            self.remaining[channel] = self.delay

    def access(self, addr, value, pending, pc):
        if addr in CACHE:
            kind = 'read' if value is None else 'write'
            self.counts[f'{kind}_{addr:#x}'] += 1
            self.sites[f'{kind}_{addr:#x}_{pc:#x}'] += 1
            return
        if addr == IPR and value is None:
            visible = pending
            self.counts['status_reads'] += 1
            self.sites[f'pending_{pc:#x}'] += 1
            for i, row in enumerate(self.channels):
                if pending & (1 << i):
                    if self.remaining[i]:
                        self.remaining[i] -= 1
                        visible &= ~(1 << i)
                        row['deferred'] += 1
                    else:
                        row['visible'] += 1
            return visible
        if addr == ICR and value is not None:
            self.counts['clear_writes'] += 1
            self.sites[f'clear_{pc:#x}'] += 1
            for i, row in enumerate(self.channels):
                if value & (1 << i) and pending & (1 << i):
                    row['cleared'] += 1
                    if self.remaining[i]:
                        row['cleared_before_visible'] += 1
                    self.remaining[i] = 0

    def seal(self, pending, pc):
        self.logs.append(dict(command=self.tag, reply_pc=hex(pc), pending=pending,
                              outstanding_delay=self.remaining.copy(),
                              counts=self.counts, sites=self.sites, channels=self.channels))
