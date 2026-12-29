"""Experimental Windows Tk owner loop. Uses the existing latest-frame queue."""
import ctypes as c
from threading import Lock,get_ident
from time import monotonic

from view_gd13my import ViewerMessages


class Present(ViewerMessages):
    """The worker publishes data and signals an event. Only the owner runs Tcl."""
    def __init__(self):
        super().__init__()
        self.guard=Lock()
        self.owner=get_ident()
        self.closed=False
        self.failures=0
        self.last_poll=None
        # Owner-only numeric totals. Never retain messages or screen content.
        self.stalls=0
        self.longest=(0.,0.,0.,0,0)
        self.cycle=None
        self.arrivals=self.draws=self.peak_ms=self.gap_ms=0
        self.kernel=c.WinDLL('kernel32',use_last_error=True)
        self.user=c.WinDLL('user32',use_last_error=True)
        h,u,i=c.c_void_p,c.c_uint32,c.c_int
        self.kernel.CreateEventW.argtypes=h,i,i,c.c_wchar_p
        self.kernel.CreateEventW.restype=h
        self.kernel.SetEvent.argtypes=(h,)
        self.kernel.CloseHandle.argtypes=(h,)
        self.wait=self.user.MsgWaitForMultipleObjectsEx
        self.wait.argtypes=(u,c.POINTER(h),u,u,u)
        self.wait.restype=u
        event=self.kernel.CreateEventW(None,False,False,None)
        if not event:
            raise c.WinError(c.get_last_error())
        self.event=(h*1)(event)

    def put(self,message):
        super().put(message)
        with self.guard:
            if self.closed:
                return
            if message[0]=='frame':
                self.arrivals+=1
            if not self.kernel.SetEvent(self.event[0]):
                self.failures+=1

    def drew(self,captured):
        now=monotonic()
        self.draws+=1
        if 0<captured<=now:
            self.peak_ms=max(self.peak_ms,1000*(now-captured))

    def close(self):
        if get_ident()!=self.owner:
            raise RuntimeError('window owner required')
        with self.guard:
            if self.closed:
                return
            self.closed=True
            if not self.kernel.CloseHandle(self.event[0]):
                raise c.WinError(c.get_last_error())

    def mark(self,now):
        if self.cycle is not None:
            start,drained,pumped,arrivals,draws=self.cycle
            if now-start>=.5:
                self.stalls+=1
                if sum(self.longest[:3])<(now-start)*1000:
                    self.longest=((drained-start)*1000,(pumped-drained)*1000,(now-pumped)*1000,
                                  self.arrivals-arrivals,self.draws-draws)

    def stall_report(self):
        return (self.stalls,*(round(v,2) for v in self.longest))

    def loop(self,root,drain,*,wake=False):
        if self.closed or get_ident()!=self.owner:
            raise RuntimeError('window owner required')
        if not wake:
            return self._pump(root,drain)
        # Tcl's Win32 notifier can enter GetMessage after PeekMessage.
        # Our separate producer event wakes MsgWait, not GetMessage.
        # A low priority, callback-free thread message keeps that wait
        # interruptible. It never sends input or advances a CE clock.
        install=self.user.SetTimer
        install.argtypes=c.c_void_p,c.c_size_t,c.c_uint32,c.c_void_p
        install.restype=c.c_size_t
        cancel=self.user.KillTimer
        cancel.argtypes=c.c_void_p,c.c_size_t
        token=install(None,0,100,None)
        if not token:
            # Retain the original, fully functional event loop.
            self.failures+=1
        try:
            return self._pump(root,drain)
        finally:
            if token and not cancel(None,token):
                raise c.WinError(c.get_last_error())

    def _pump(self,root,drain):
        from _tkinter import DONT_WAIT
        if self.closed or get_ident()!=self.owner:
            raise RuntimeError('window owner required')
        running=True

        def destroy(event):
            nonlocal running
            if event.widget is root:
                running=False
        root.bind('<Destroy>',destroy,add='+')
        # Bounded turns for both producers. Wake on input and display work
        # even without a Tcl timer. The timeout also services ordinary Tk timers.
        idle=0
        while running:
            now=monotonic()
            if self.last_poll is not None:
                self.gap_ms=max(self.gap_ms,1000*(now-self.last_poll))
            self.last_poll=now
            self.mark(now)
            arrivals,draws=self.arrivals,self.draws
            pending=drain()
            drained=monotonic()
            processed=0
            while running and processed<32 and root.tk.dooneevent(DONT_WAIT):
                processed+=1
            if not running:
                break
            self.cycle=(now,drained,monotonic(),arrivals,draws)
            if pending or processed==32:
                continue
            # QS_ALLINPUT includes keyboard, mouse, paint and sent messages.
            # Do not spin on an old message that Tcl could not consume.
            reason=self.wait(1,self.event,16,0x04FF,4 if idle<2 else 0)
            if reason not in (0,1,258):
                raise c.WinError(c.get_last_error())
            idle=idle+1 if reason==1 and not processed else 0

    def report(self):
        with self.guard:
            return self.arrivals,self.draws,round(self.gap_ms,2),round(self.peak_ms,2),self.failures
