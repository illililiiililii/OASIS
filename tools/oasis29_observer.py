"""OASIS disposable PC observer. No access to device paths or guest firmware."""
from os import fsync

from struct import Struct
from oasis29_capture import Capture, KEY, SECTOR, SIZE, digest

HEADER = Struct('<IIII32s')
STEP = KEY.size + SECTOR


class Observer:
    def __init__(self, sink, original, pin):
        if sink.seek(0, 2):
            raise ValueError('fresh scratch stream required')
        self.store = Capture(original, pin)
        self.sink = sink
        self.count = self.offset = 0
        self.chain = pin
        self.origins = {}

    def confirm(self, sector, data):
        if type(data) is not bytes or len(data)>65536*SECTOR:
            raise ValueError('invalid MMC payload')
        ticket, extra = self.store.prepare(sector, data)
        body = HEADER.pack(self.count+1, sector, len(data)//SECTOR, len(extra), digest(data))+extra
        link = digest(self.chain+body)
        record = body+link
        s = self.sink
        if s.seek(0, 2) != self.offset or s.write(record) != len(record):
            raise OSError('incomplete checkpoint')
        s.flush()
        fsync(s.fileno())
        if s.seek(self.offset) != self.offset or s.read(len(record)+1) != record:
            raise OSError('readback failure')
        # Validate the full first-touch records for every reused sector.
        # Check after append so a damaged old record cannot authorize publication.
        affected = {self.origins[i] for i in range(sector, sector+len(data)//SECTOR)
                    if i in self.origins}
        for pos, length, fingerprint in sorted(affected):
            if s.seek(pos) != pos or digest(s.read(length)) != fingerprint:
                raise OSError('changed first preimage record')
        origin = self.offset, len(record), digest(record)
        for j in range(0, len(extra), STEP):
            i, = KEY.unpack_from(extra, j)
            self.origins[i] = origin
        self.store.release(ticket, extra)
        self.offset += len(record)
        self.count += 1
        self.chain = link


def recover(raw, pin, expected_tip):
    # A separately trusted tip is required. Neither journal nor hashes
    # are an identity or a substitute for authentication.
    if type(pin) is not bytes or len(pin) != 32:
        raise ValueError('invalid baseline hash')
    if type(expected_tip) is not bytes or len(expected_tip) != 32:
        raise ValueError('invalid transaction tip')
    if type(raw) is not bytes or len(raw) < HEADER.size + 32:
        raise ValueError('missing checkpoint')
    if raw[-32:] != expected_tip:
        raise ValueError('wrong transaction tip')
    seen = {}
    pos = seq = 0
    chain = pin
    while pos < len(raw):
        if len(raw)-pos < HEADER.size+32:
            raise ValueError('truncated header')
        n, first, length, size, _ = HEADER.unpack_from(raw, pos)
        stop = pos+HEADER.size+size
        if (n != seq+1 or not 1 <= length <= 65536 or first < 3072
                or first+length > SIZE//SECTOR or size % STEP or size > STEP*length
                or stop+32 > len(raw)):
            raise ValueError('bad checkpoint bounds')
        chain = digest(chain+raw[pos:stop])
        if chain != raw[stop:stop+32]:
            raise ValueError('changed checkpoint')
        at = pos+HEADER.size
        for i in range(first, first+length):
            if i in seen:
                continue
            if at+STEP > stop or KEY.unpack_from(raw,at)[0] != i:
                raise ValueError('missing first preimage')
            seen[i] = raw[at:at+STEP]
            at += STEP
        if at != stop:
            raise ValueError('extra preimage')
        pos = stop+32
        seq = n
    return b''.join(seen[i] for i in sorted(seen))
