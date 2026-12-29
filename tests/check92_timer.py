"""Compare local wait latency and scoped resource lifetime. Do not change timer resolution."""
from ctypes import WinDLL, byref, c_ulong, c_void_p
from statistics import median
from threading import Event
from time import perf_counter

from oasis92_idle import Wake


def handles():
    count = c_ulong()
    if not WinDLL('kernel32').GetProcessHandleCount(c_void_p(-1),byref(count)):
        raise OSError('no process handle count')
    return count.value


def check():
    if not __debug__:
        raise ValueError('checks required')
    with Wake() as timer:
        if not timer.handles:
            raise RuntimeError('high resolution timer unavailable')
        for wake in Event(),timer:
            for ms in (1,3,5,8):
                values=[]
                for _ in range(20):
                    start=perf_counter()
                    assert not wake.wait(ms/1000)
                    values.append((perf_counter()-start)*1000)
                print(type(wake).__name__,ms,[round(f(values),3) for f in (min,median,max)])
        before=handles()
        for i in range(100):
            with Wake() as trial:
                assert trial.handles
                trial.set()
                assert trial.wait(.001)
        after=handles()
        print('handles',before,after)
        assert before==after


if __name__=='__main__':
    check()
