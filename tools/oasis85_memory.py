"""PC replay only. Attribute private committed regions after worker teardown."""
import ctypes as c
import sys


class MBI(c.Structure):
    _fields_ = [('base', c.c_void_p), ('origin', c.c_void_p), ('initial', c.c_uint32),
                ('partition', c.c_uint16), ('size', c.c_size_t), ('state', c.c_uint32),
                ('protect', c.c_uint32), ('kind', c.c_uint32)]


class HeapSummary(c.Structure):
    _fields_ = [('cb', c.c_uint32), ('allocated', c.c_size_t), ('committed', c.c_size_t),
                ('reserved', c.c_size_t), ('reserve_max', c.c_size_t)]


def process_heap():
    """Windows default heap only. Does not include all private allocations."""
    k = c.WinDLL('kernel32', use_last_error=True)
    get = k.GetProcessHeap
    get.restype = c.c_void_p
    measure = k.HeapSummary
    measure.argtypes = (c.c_void_p, c.c_uint32, c.POINTER(HeapSummary))
    status = HeapSummary(c.sizeof(HeapSummary))
    if not measure(get(), 0, c.byref(status)):
        raise c.WinError(c.get_last_error())
    if not 0 < status.allocated <= status.committed <= status.reserved:
        raise ValueError('inconsistent host heap accounting')
    return dict(allocated=status.allocated, committed=status.committed,
                reserved=status.reserved, slack=status.committed-status.allocated)


def heaps86():
    """Measure this isolated replay's Windows heaps, including non-default ones.

    No heap walks, trim, or process handles. Discard the entire sample if the
    list changes across the measurements. Do not export addresses.
    """
    if sys.platform != 'win32' or c.sizeof(MBI) != 48:
        raise ValueError('requires a 64-bit Windows replay host')
    k = c.WinDLL('kernel32', use_last_error=True)
    get = k.GetProcessHeaps
    get.argtypes = (c.c_uint32, c.POINTER(c.c_void_p))
    get.restype = c.c_uint32
    one = k.GetProcessHeap
    one.restype = c.c_void_p
    primary = one()
    measure = k.HeapSummary
    measure.argtypes = (c.c_void_p, c.c_uint32, c.POINTER(HeapSummary))

    def snapshot():
        handles = (c.c_void_p * 256)()
        n = get(len(handles), handles)
        if not 0 < n <= len(handles):
            raise ValueError('invalid heap list')
        result = set(handles[:n])
        if primary not in result or None in result or len(result) != n:
            raise ValueError('ambiguous heap set')
        return result

    handles = snapshot()
    allocated = committed = reserved = 0
    for handle in handles:
        s = HeapSummary(c.sizeof(HeapSummary))
        if not measure(handle, 0, c.byref(s)):
            raise c.WinError(c.get_last_error())
        if not s.allocated <= s.committed <= s.reserved:
            raise ValueError('inconsistent heap sizes')
        allocated += s.allocated
        committed += s.committed
        reserved += s.reserved
    if snapshot()!=handles:
        raise RuntimeError('unstable heap list')
    return dict(count=len(handles),allocated=allocated,committed=committed,
                reserved=reserved,slack=committed-allocated)


def sample(*, ranges=False):
    if sys.platform != 'win32' or c.sizeof(MBI) != 48:
        raise ValueError('requires a 64-bit Windows replay host')
    k = c.WinDLL('kernel32', use_last_error=True)
    query = k.VirtualQuery
    query.argtypes = (c.c_void_p, c.POINTER(MBI), c.c_size_t)
    query.restype = c.c_size_t
    info = MBI()
    addr = 0
    origins = {}
    values = dict(code=0, writable=0, other=0, regions=0)
    while query(addr, c.byref(info), c.sizeof(info)):
        if ranges and info.kind == 0x20000 and info.state in (0x1000,0x2000):
            # Group commit and reserve by allocation, without exporting addresses.
            extent=origins.setdefault(info.origin,[0,0,0])
            extent[0]+=info.size
            if info.state==0x1000:
                extent[1]+=info.size
                extent[2]+=1
        if info.kind == 0x20000 and info.state == 0x1000:
            prot = info.protect & 255
            key = 'code' if prot & 0xf0 else 'writable' if prot in (4, 8) else 'other'
            values[key] += info.size
            values['regions'] += 1
        if not info.size or (info.base or 0) + info.size <= addr:
            raise ValueError('invalid region advance')
        addr = (info.base or 0) + info.size
    if c.get_last_error() != 87 or not values['writable']:
        raise OSError(c.get_last_error(), 'incomplete VirtualQuery walk')
    values['blocks'] = sys.getallocatedblocks()
    if ranges:
        if sum(x[1] for x in origins.values())!=sum(values[k] for k in ('code','writable','other')):
            raise ValueError('private mapping totals')
        values['arenas86']=[dict(span=s,committed=u,pieces=p)
                            for s,u,p in sorted(origins.values(),reverse=True) if s>=4<<20]
    return values
