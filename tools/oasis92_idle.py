"""A private, interruptible Windows wait for the idle second desktop.

The guest worker owns both handles. UI threads can only signal while they
are published. No global timer resolution or guest time is changed.
"""
import ctypes as c
from threading import Event, Lock, get_ident


class Wake:
    def __init__(self):
        self.active = Event()
        self.lock = Lock()
        self.handles = None
        self.owner = None

    def __enter__(self):
        if self.owner is not None:
            raise RuntimeError('idle timer already owned')
        self.owner = get_ident()
        try:
            api = c.WinDLL('kernel32',use_last_error=True)
            handle, uint, flag = c.c_void_p,c.c_uint32,c.c_int
            api.CreateEventW.argtypes = handle,flag,flag,c.c_wchar_p
            api.CreateEventW.restype = handle
            api.CreateWaitableTimerExW.argtypes = handle,c.c_wchar_p,uint,uint
            api.CreateWaitableTimerExW.restype = handle
            api.SetWaitableTimer.argtypes = handle,c.POINTER(c.c_int64),flag,handle,handle,flag
            api.WaitForMultipleObjects.argtypes = uint,c.POINTER(handle),flag,uint
            api.WaitForMultipleObjects.restype = uint
            api.SetEvent.argtypes = (handle,)
            api.ResetEvent.argtypes = (handle,)
            api.CloseHandle.argtypes = (handle,)
        except (AttributeError,OSError):
            return self
        # HIGH_RESOLUTION, SYNCHRONIZE | TIMER_MODIFY_STATE. Unsupported
        # hosts stay unpaced. Both objects are unnamed and non-inheritable.
        timer = api.CreateWaitableTimerExW(None,None,2,0x100002)
        if not timer:
            return self
        trigger = api.CreateEventW(None,1,0,None)
        if not trigger:
            api.CloseHandle(timer)
            return self
        self.api = api
        with self.lock:
            self.handles = (handle*2)(trigger,timer)
        return self

    def __exit__(self,*unused):
        if get_ident()!=self.owner:
            raise RuntimeError('idle timer must close on owner')
        with self.lock:
            handles, self.handles = self.handles, None
            self.owner = None
        if handles:
            for handle in handles:
                self.api.CloseHandle(handle)

    def set(self):
        with self.lock:
            self.active.set()
            if self.handles:
                self.api.SetEvent(self.handles[0])

    def clear(self):
        with self.lock:
            self.active.clear()
            if self.handles:
                self.api.ResetEvent(self.handles[0])

    def is_set(self):
        return self.active.is_set()

    def wait(self,seconds):
        if not self.handles or self.active.is_set():
            return self.active.is_set()
        if get_ident()!=self.owner or not 0 < seconds <= .008:
            raise ValueError('bounded wait on guest owner required')
        due = c.c_int64(-max(1,int(seconds*10_000_000)))
        if not self.api.SetWaitableTimer(self.handles[1],c.byref(due),0,None,None,0):
            return False
        # Manual-reset wake wins a simultaneous timer event. A new arm
        # replaces the outstanding due time after a wake.
        return self.api.WaitForMultipleObjects(2,self.handles,0,16)==0
