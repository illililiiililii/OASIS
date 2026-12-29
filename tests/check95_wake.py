"""Exercise an actual GetMessage stall, confined to this new thread's queue."""
from concurrent.futures import ThreadPoolExecutor
import ctypes as c
from ctypes.wintypes import MSG,HWND
import json
from threading import Thread,Event
from time import monotonic
from types import SimpleNamespace

from oasis94_present import Present


def test_wait(wake):
    owner=Present()
    api=c.WinDLL('user32',use_last_error=True)
    api.SetTimer.restype=c.c_size_t
    api.KillTimer.argtypes=HWND,c.c_size_t
    stop=Event()
    measurements=[]
    sequence=[]
    class Owner:
        def bind(self,name,call,add):
            assert name=='<Destroy>'
            self.destroy=call

        def dooneevent(self,flags):
            if measurements:
                self.destroy(SimpleNamespace(widget=self))
                return 0
            msg=MSG()
            begin=monotonic()
            # No competing application windows on this thread. A normal
            # timer provides the upper bound in both configurations.
            assert api.GetMessageW(c.byref(msg),None,0,0)==1
            assert msg.message==0x113 and not msg.hWnd and not msg.lParam
            measurements.append((round((monotonic()-begin)*1000,3),msg.wParam))
            return 0
    root=Owner()
    root.tk=root
    def publish():
        while not stop.wait(.02):
            sequence.append(monotonic())
            owner.put(('frame',len(sequence)))
    thread=Thread(target=publish)
    alarm=api.SetTimer(None,0,1350,None)
    assert alarm
    try:
        thread.start()
        owner.loop(root,lambda:False,wake=wake)
        ms,token=measurements[0]
        assert bool(token!=alarm)==wake
        assert (ms<500 if wake else ms>=1200)
        assert len(sequence)>0 and owner.failures==0
        if wake:
            assert not api.KillTimer(None,token)  # already removed by owner
        return dict(wake=wake,blocked_ms=ms,producer_updates=len(sequence),
                    stale_waits=owner.stalls,signal_errors=owner.failures)
    finally:
        stop.set()
        thread.join()
        assert api.KillTimer(None,alarm)
        owner.close()


def report():
    if not __debug__:
        raise ValueError('checks required')
    rows=[]
    for wake in False,True,True,False:
        with ThreadPoolExecutor(max_workers=1) as pool:
            rows.append(pool.submit(test_wait,wake).result())
    return rows


if __name__=='__main__':
    print(json.dumps(report(),allow_nan=False))
