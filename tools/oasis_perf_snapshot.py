"""Research-only cached Unicorn framebuffer reads; not connected to the viewer."""
from collections import Counter, OrderedDict
import ctypes
import sys
import weakref

from unicorn import UcError
from unicorn.unicorn_py3.unicorn import uclib


class SnapshotReader:
    """Return stable immutable snapshots, reusing them only after a full compare.

    This targets one single-threaded Unicorn instance. Entries outside the
    bounded cache use the normal public Python API. No guest memory is mapped,
    modified, or sampled only partially.
    """
    def __init__(self, cpu, *, max_entries=2, max_bytes=4 * 1024 * 1024):
        if sys.platform != 'win32':
            raise OSError('experimental comparator currently supports Windows only')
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


def install_snapshot_reader(run):
    """Install only on one run's LCD capture path; keep other readers intact."""
    cpu = run.cpu
    reader = SnapshotReader(cpu)
    original = run.display.capture_rgb
    capture_ref = weakref.WeakMethod(original)

    def cached_capture(read_ram, contains_ram):
        capture = capture_ref()
        if capture is None:
            raise ReferenceError('LCD display no longer exists')
        if getattr(read_ram, '__self__', None) is cpu:
            return capture(reader, contains_ram)
        return capture(read_ram, contains_ram)

    run.display.capture_rgb = cached_capture
    return reader
