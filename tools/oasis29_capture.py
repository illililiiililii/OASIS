"""OASIS power-cut model. Never accepts paths or writes a device.

A new transaction cannot expose data until a *separate* preimage check
has completed. An authenticated, durable store is an unmet prerequisite.
"""
from oasis29_shadow import digest, SECTOR, SIZE, KEY


class Capture:
    def __init__(self, source, pin):
        if type(source) is not bytes or len(source) != SIZE or digest(source) != pin:
            raise ValueError('untrusted baseline')
        self._source = source
        self._saved = {}
        self._pending = None


    def prepare(self, sector, data):
        if self._pending is not None:
            raise ValueError('in flight')
        if (type(sector) is not int or type(data) is not bytes or not data or len(data) % SECTOR
                or sector < 3072 or sector * SECTOR + len(data) > SIZE):
            raise ValueError('outside capture scope')
        end = sector + len(data)//SECTOR
        extra = b''.join(KEY.pack(i)+self._source[i*SECTOR:(i+1)*SECTOR]
                         for i in range(sector, end) if i not in self._saved)
        ticket = object()
        self._pending = (ticket, sector, data, extra)
        return ticket, extra

    def release(self, version, readback):
        if self._pending is None:
            raise ValueError('no reservation')
        seq, start, data, expected = self._pending
        if seq is not version or type(readback) is not bytes or readback != expected:
            raise ValueError('preimage not confirmed')
        for offset in range(0, len(expected), KEY.size+SECTOR):
            i, = KEY.unpack_from(expected, offset)
            self._saved[i] = expected[offset:offset+KEY.size+SECTOR]
        self._pending = None
        return start, data

    def checkpoint(self):
        if self._pending is not None:
            raise ValueError('in flight')
        return b''.join(self._saved[i] for i in sorted(self._saved))
