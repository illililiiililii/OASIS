"""Isolated PC plane transfer. No CE or DMA address crosses the native ABI."""
import ctypes as ct
from io import BytesIO

from host92_video import Planar,OUTPUT


def system_copy():
    # LOAD_LIBRARY_SEARCH_SYSTEM32. Absence must fail the explicit experiment.
    copy=ct.WinDLL('mfplat.dll',winmode=0x800).MFCopyImage
    copy.argtypes=[ct.c_void_p,ct.c_long,ct.c_void_p,ct.c_long,ct.c_uint32,ct.c_uint32]
    copy.restype=ct.c_long
    return copy


class Planes(Planar):
    def __init__(self):
        self.copy=system_copy()
        super().__init__()

    def _pack(self,frame):
        planes=tuple(self._planes(frame))
        # Check all source lengths, pitches and byte views before transfer.
        if sum(w*h for src,w,h,pitch in planes)!=OUTPUT or any(src.readonly for src,*_ in planes):
            raise ValueError('inaccessible picture')
        with BytesIO() as store:
            store.seek(OUTPUT-1)
            store.write(b'\0')
            offset=0
            with store.getbuffer() as dst:
                for src,w,h,pitch in planes:
                    if offset+w*h>dst.nbytes:
                        raise ValueError('plane outside stage')
                    # Views pin both exporters through this synchronous call.
                    # Do not leave exported slices in exception tracebacks.
                    target=ct.addressof(ct.c_char.from_buffer(dst,offset))
                    source=ct.addressof(ct.c_char.from_buffer(src))
                    status=self.copy(target,w,source,pitch,w,h)
                    if status!=0:
                        raise ValueError('plane transfer failed')
                    offset+=w*h
            # The presenter's bytes cannot be recycled by the next AU.
            return store.getvalue()
