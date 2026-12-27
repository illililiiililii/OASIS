"""Attribute Windows thread samples of the current PC replay only. No remote handles."""
import ctypes as C
from ctypes import wintypes as W
import os
from pathlib import PureWindowsPath
import threading
import time


class Probe:
    def __init__(self, process):
        if os.name!='nt' or process.pid!=os.getpid():
            raise ValueError('local Windows replay only')
        self.proc=process
        self.main=threading.main_thread().native_id
        self.kernel=C.WinDLL('kernel32',use_last_error=True)
        self.nt=C.WinDLL('ntdll')
        self.kernel.OpenThread.argtypes=W.DWORD,W.BOOL,W.DWORD
        self.kernel.OpenThread.restype=W.HANDLE
        self.kernel.GetProcessIdOfThread.argtypes=[W.HANDLE]
        self.kernel.GetProcessIdOfThread.restype=W.DWORD
        self.kernel.CloseHandle.argtypes=[W.HANDLE]
        self.kernel.CloseHandle.restype=W.BOOL
        self.kernel.GetModuleHandleExW.argtypes=W.DWORD,C.c_void_p,C.POINTER(W.HMODULE)
        self.kernel.GetModuleHandleExW.restype=W.BOOL
        self.kernel.GetModuleFileNameW.argtypes=W.HMODULE,W.LPWSTR,W.DWORD
        self.kernel.GetModuleFileNameW.restype=W.DWORD
        self.query=getattr(self.nt,'NtQueryInformationThread',None)
        if self.query:
            self.query.argtypes=W.HANDLE,C.c_int,C.c_void_p,W.ULONG,C.c_void_p
            self.query.restype=W.LONG
        self.epochs={}
        self.serial=0
        self.t0=time.monotonic()

    def module(self,tid):
        if self.query is None:
            return 'unsupported'
        h=self.kernel.OpenThread(0x40,False,tid)  # THREAD_QUERY_INFORMATION
        if not h:
            return 'gone-or-denied'
        try:
            if self.kernel.GetProcessIdOfThread(h)!=os.getpid():
                return 'gone'
            address=C.c_void_p()
            if self.query(h,9,C.byref(address),C.sizeof(address),None)!=0 or not address.value:
                return 'unavailable'
            m=W.HMODULE()
            if not self.kernel.GetModuleHandleExW(4|2,address,C.byref(m)):  # from address, unchanged ref
                return 'anonymous'
            buf=C.create_unicode_buffer(1024)
            if not 0<self.kernel.GetModuleFileNameW(m,buf,len(buf))<len(buf):
                return 'unknown'
            return f'{PureWindowsPath(buf.value).name.lower()}+{address.value-m.value:x}'
        finally:
            if not self.kernel.CloseHandle(h):
                raise C.WinError(C.get_last_error())

    def snapshot(self):
        ids={x.native_id for x in threading.enumerate()}
        samples=self.proc.threads()
        if self.main not in {t.id for t in samples}:
            raise RuntimeError('lost main')
        others=[]
        active={}
        for t in samples:
            if t.id==self.main:
                continue
            mod=self.module(t.id)
            old=self.epochs.get((t.id,mod))
            cpu=round(1000*(t.user_time+t.system_time))
            if not old or old[1]>cpu:
                self.serial+=1
                epoch=self.serial
            else:
                epoch=old[0]
            active[t.id,mod]=(epoch,cpu)
            others.append(dict(sample_id=epoch,module=mod,cpu_ms=cpu,python=t.id in ids))
        # A gap ends the sample series, even if Windows later recycles the TID.
        self.epochs=active
        return dict(seconds=round(time.monotonic()-self.t0,3),other=others,
                    handles=self.proc.num_handles(),private=self.proc.memory_info().private)

    def tail(self):
        start=time.monotonic()
        samples=[]
        for sec in (0,1,5,15,35,65):
            time.sleep(max(0,start+sec-time.monotonic()))
            samples.append(self.snapshot())
        return samples
