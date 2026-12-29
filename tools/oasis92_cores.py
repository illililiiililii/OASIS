"""A temporary CPU allocation for an unclaimed secondary desktop on hybrid Windows."""
from ctypes import POINTER, byref, c_size_t, c_uint32, c_void_p, create_string_buffer
from errno import EACCES
from struct import unpack_from


def efficient_mask(data, allowed):
    """Use whole, unallocated efficiency cores in one processor group only."""
    offset = seen = 0
    rows = {}
    while offset < len(data):
        if offset+8 > len(data):
            return 0
        length, kind = unpack_from('<II',data,offset)
        if length < 8 or offset+length > len(data):
            return 0
        if kind == 0:
            if length < 24:
                return 0
            group, logical, core, _, _, rank, flags = unpack_from('<H6B',data,offset+12)
            if group or logical >= 64 or seen & (1<<logical):
                return 0
            seen |= 1<<logical
            rows.setdefault(core,[]).append((logical,rank,flags))
        offset += length
    if not seen or seen != allowed:
        return 0
    ranks = {rank for row in rows.values() for _,rank,_ in row}
    if len(ranks) < 2:
        return 0
    low = min(ranks)
    cores = [row for row in rows.values() if all(rank == low and not flags & 3 for _,rank,flags in row)]
    if len(cores) < 2:
        return 0
    return sum(1<<logical for row in cores for logical,_,_ in row)


class CurrentDesktop:
    def __init__(self):
        from ctypes import WinDLL, sizeof
        if sizeof(c_void_p) != 8:
            raise OSError('Win64 only')
        self.win = win = WinDLL('kernel32',use_last_error=True)
        win.GetCurrentProcess.restype = c_void_p
        self.handle = win.GetCurrentProcess()
        win.GetProcessAffinityMask.argtypes = [c_void_p,POINTER(c_size_t),POINTER(c_size_t)]
        win.SetProcessAffinityMask.argtypes = [c_void_p,c_size_t]
        win.GetSystemCpuSetInformation.argtypes = [c_void_p,c_uint32,POINTER(c_uint32),c_void_p,c_uint32]

    def masks(self):
        current, system = c_size_t(), c_size_t()
        if not self.win.GetProcessAffinityMask(self.handle,byref(current),byref(system)):
            raise OSError('affinity unavailable')
        return current.value, system.value

    def topology(self):
        size = c_uint32()
        query = self.win.GetSystemCpuSetInformation
        query(None,0,byref(size),self.handle,0)
        if not 0 < size.value < 1<<20:
            raise OSError('no CPU sets')
        data = create_string_buffer(size.value)
        if not query(data,len(data),byref(size),self.handle,0):
            raise OSError('topology changed')
        return data.raw[:size.value]

    def apply(self,mask):
        if not self.win.SetProcessAffinityMask(self.handle,mask):
            raise OSError('affinity retained')


class Allocation:
    def __init__(self, desktop):
        self.desktop = desktop
        self.held = self.original = 0

    def take(self):
        if self.held:
            return False
        current,system = self.desktop.masks()
        if current != system:
            return False  # user/job restrictions take precedence
        low = efficient_mask(self.desktop.topology(),current)
        if not low or self.desktop.masks() != (current,system):
            return False
        self.desktop.apply(low)
        self.held,self.original = low,current
        return True

    def restore(self):
        if self.held:
            if self.desktop.masks() == (self.held,self.original):
                self.desktop.apply(self.original)
            self.held = 0


def occupied(path):
    import msvcrt
    with path.open('r+b') as lock:
        lock.seek(0,2)
        try:
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError as error:
            return error.errno == EACCES
        msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
        return False


def companion(stack,path,report):
    """Optional only. Never target the original owner or a different process."""
    try:
        if not occupied(path):
            return None
        lease = Allocation(CurrentDesktop())
        if not lease.take():
            return None
    except (ImportError,AttributeError,OSError):
        return None

    def release():
        if not lease.held:
            return
        try:
            lease.restore()
        except OSError:
            report('cores92','restore-unavailable')
            return
        report('cores92','released')
    stack.callback(release)
    report('cores92','secondary')
    return release
