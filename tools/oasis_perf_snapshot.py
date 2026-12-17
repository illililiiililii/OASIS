"""Optional PC LCD snapshots adapted from Terra ed344d4. Disabled by default."""
from collections import Counter, OrderedDict
import ctypes
import sys
from copy import copy
from threading import get_ident
from types import MethodType

from unicorn import UcError
from unicorn.unicorn_py3.unicorn import uclib


class SnapshotReader:
    """Return stable immutable snapshots, reusing them only after a full compare.

    This targets one single-threaded Unicorn instance. Entries outside the
    bounded cache use the normal public Python API. No guest memory is mapped,
    modified, or sampled only partially.
    """
    def __init__(self, cpu, *, audit=False, max_entries=2, max_bytes=4 * 1024 * 1024):
        if sys.platform != 'win32':
            raise OSError('experimental comparator currently supports Windows only')
        self.owner = get_ident()
        self.audit, self.compared = audit, 0
        self.cpu = cpu
        self.max_entries = max_entries
        self.max_bytes = max_bytes
        self.cache = OrderedDict()
        self.size_counts = Counter()
        self.memcmp = ctypes.CDLL('msvcrt').memcmp
        self.memcmp.argtypes = (ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t)
        self.memcmp.restype = ctypes.c_int
        self.hits = self.misses = self.changes = self.fallbacks = 0

    def __call__(self, address, size):
        self.size_counts[size] += 1
        if size <= 0 or size > self.max_bytes or self.max_entries < 1:
            self.fallbacks += 1
            return self.cpu.mem_read(address, size)
        key = (address, size)
        entry = self.cache.get(key)
        if entry is None:
            if len(self.cache) >= self.max_entries:
                self.cache.popitem(last=False)
            entry = [ctypes.create_string_buffer(size), None, None]
            self.cache[key] = entry
        else:
            self.cache.move_to_end(key)
        status = uclib.uc_mem_read(self.cpu._uch, address, entry[0], size)
        if status:
            raise UcError(status, address, size)
        if entry[1] is not None and self.memcmp(entry[0], entry[2], size) == 0:
            self.hits += 1
            return entry[1]
        if entry[1] is not None:
            self.changes += 1
        data = entry[0].raw
        entry[1], entry[2] = data, ctypes.c_char_p(data)
        self.misses += 1
        return data

    def capture(self, display, read_ram, contains_ram):
        if (type(read_ram) is not MethodType or read_ram.__self__ is not self.cpu or
                read_ram.__func__ is not getattr(type(self.cpu), 'mem_read', None) or
                get_ident() != self.owner):
            return display._capture_rgb(read_ram, contains_ram)
        result = display._capture_rgb(self, contains_ram)
        if self.audit:
            # Compare the full composed frame on the stopped ARM thread.
            # Do not allow the reference path to hit a prior scanout.
            raw = copy(display)
            raw._last_scanout = raw._last_capture = None
            # The independent reference must not invoke a separately
            # installed native compositor on the copied display.
            raw._rgb565_blender = None
            if result != raw._capture_rgb(read_ram, contains_ram):
                raise ValueError('snapshot and uncached LCD differ')
            self.compared += 1
        return result


def install_snapshot_reader(run, *, audit=False):
    reader = SnapshotReader(run.cpu, audit=audit)
    run.display._snapshot_reader = reader
    return reader
