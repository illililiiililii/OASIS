"""PC replay only. Attribute private committed regions after worker teardown."""
import ctypes as c
import sys


class MBI(c.Structure):
    _fields_ = [('base', c.c_void_p), ('origin', c.c_void_p), ('initial', c.c_uint32),
                ('partition', c.c_uint16), ('size', c.c_size_t), ('state', c.c_uint32),
                ('protect', c.c_uint32), ('kind', c.c_uint32)]


def sample():
    if sys.platform != 'win32' or c.sizeof(MBI) != 48:
        raise ValueError('requires a 64-bit Windows replay host')
    k = c.WinDLL('kernel32', use_last_error=True)
    query = k.VirtualQuery
    query.argtypes = (c.c_void_p, c.POINTER(MBI), c.c_size_t)
    query.restype = c.c_size_t
    info = MBI()
    addr = 0
    values = dict(code=0, writable=0, other=0, regions=0)
    while query(addr, c.byref(info), c.sizeof(info)):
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
    return values
