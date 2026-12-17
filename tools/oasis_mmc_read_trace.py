"""Bounded observations of completed virtual MMC read requests, no data bytes."""
from collections import deque
import struct
from hashlib import sha256
from time import monotonic


class ReadTrace(deque):
    def __init__(self, ticks, *, cap=30000, now=monotonic):
        super().__init__(maxlen=32)
        self.ticks, self.cap, self.now = ticks, cap, now
        self.records, self.dropped, self.errors = [], 0, 0

    def append(self, request):
        # Preserve the original recent-read deque even if observation fails.
        super().append(request)
        try:
            if len(self.records) >= self.cap:
                self.dropped += 1
                return
            lba, count = request
            self.records.append({'lba': lba, 'sectors': count,
                                 'ticks': self.ticks(), 'host_monotonic': self.now()})
        except Exception:
            self.errors += 1

    def report(self, first_lba, partitions):
        return {'scope': 'virtual MMC completed read-request entries, not physical IO timing',
                'first_lba': first_lba, 'capacity': self.cap, 'dropped': self.dropped,
                'errors': self.errors, 'partitions': partitions, 'records': self.records}


def partition_table(path):
    with path.open('rb') as file:
        mbr = file.read(512)
    if len(mbr) != 512 or mbr[510:] != b'\x55\xaa':
        raise ValueError('invalid MBR')
    entries = []
    for index in range(4):
        entry = mbr[446 + index * 16:462 + index * 16]
        start, count = struct.unpack_from('<II', entry, 8)
        if entry[4] and count:
            entries.append({'index': index + 1, 'type': entry[4], 'start': start, 'sectors': count})
    return {'mbr_sha256': sha256(mbr).hexdigest(), 'entries': entries}
