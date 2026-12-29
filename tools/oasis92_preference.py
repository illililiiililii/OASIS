"""Optional Win64 scheduling preference for the calling virtual ARM thread only."""
from contextlib import contextmanager
from ctypes import POINTER, byref, c_uint32, c_void_p
from struct import unpack_from
from threading import get_ident

from oasis92_cores import CurrentDesktop


def preferred(data,mask):
    """Return real CPU Set IDs for at least two available fast physical cores."""
    offset=seen=0
    rows={}
    layout={}
    while offset<len(data):
        if offset+8>len(data):
            return ()
        length,kind=unpack_from('<II',data,offset)
        if length<8 or offset+length>len(data):
            return ()
        if kind==0:
            if length<24:
                return ()
            ident,group,cpu,core,_,_,rank,flags=unpack_from('<IH6B',data,offset+8)
            if (group or cpu>=64 or seen&(1<<cpu) or ident in rows
                    or layout.setdefault(core,rank)!=rank):
                return ()
            rows[ident]=core,rank,flags
            seen|=1<<cpu
        offset+=length
    ranks=set(layout.values())
    if not seen or seen!=mask or len(ranks)<2:
        return ()
    high=max(ranks)
    available={k:core for k,(core,rank,flags) in rows.items() if rank==high and not flags&3}
    if len(set(available.values()))<2:
        return ()
    return tuple(sorted(available))


class LocalThread(CurrentDesktop):
    def __init__(self):
        super().__init__()
        api=self.win
        api.GetCurrentThread.restype=c_void_p
        self.thread=api.GetCurrentThread()
        self.owner=get_ident()
        num=c_uint32
        for f in (api.GetThreadSelectedCpuSets,api.GetProcessDefaultCpuSets):
            f.argtypes=[c_void_p,POINTER(num),num,POINTER(num)]
        api.SetThreadSelectedCpuSets.argtypes=[c_void_p,POINTER(num),num]

    def read(self,process=False):
        if get_ident()!=self.owner:
            raise RuntimeError('different thread')
        length=c_uint32()
        values=(c_uint32*64)()
        ok=(self.win.GetProcessDefaultCpuSets(self.handle,values,len(values),byref(length)) if process else
            self.win.GetThreadSelectedCpuSets(self.thread,values,len(values),byref(length)))
        if not ok or length.value>64:
            raise OSError('CPU sets unavailable')
        return tuple(sorted(values[:length.value]))

    def set_ids(self,selection):
        if get_ident()!=self.owner:
            raise RuntimeError('different thread')
        data=(c_uint32*len(selection))(*selection) if selection else None
        if not self.win.SetThreadSelectedCpuSets(self.thread,data,len(selection)):
            raise OSError('unable to set thread preference')


@contextmanager
def request(local):
    current,system=local.masks()
    selected=()
    if current==system and not local.read(True) and not local.read():
        candidate=preferred(local.topology(),current)
        if (candidate and local.masks()==(current,system) and not local.read(True) and not local.read()):
            local.set_ids(candidate)
            selected=candidate
    try:
        if selected and local.read()!=selected:
            raise RuntimeError('preference changed during setup')
        yield selected
    finally:
        if selected and local.read()==selected:
            local.set_ids(())
            if local.read():
                raise RuntimeError('preference retained')
