"""Synthetic, invisible Tk fixture only. No foreign window, no screenshot storage."""
import ctypes as c
from ctypes.wintypes import HWND,DWORD,HDC,HGDIOBJ
import json
import os
from queue import Empty
from threading import Thread,Event
from time import monotonic
import tkinter as tk
from PIL import Image

from check94_present import sequence,upload_picture,Present


def capture(hwnd):
    u,g=c.windll.user32,c.windll.gdi32
    u.GetDC.restype=HDC
    g.CreateCompatibleDC.restype=HDC
    g.CreateCompatibleBitmap.restype=HGDIOBJ
    g.SelectObject.restype=HGDIOBJ
    pid=DWORD()
    h=HWND(hwnd)
    assert u.GetWindowThreadProcessId(h,c.byref(pid)) and pid.value==os.getpid()
    assert not u.IsWindowVisible(h)
    dc=HDC(u.GetDC(h))
    assert dc
    dst=HDC(g.CreateCompatibleDC(dc))
    bmp=HGDIOBJ(g.CreateCompatibleBitmap(dc,800,480))
    assert dst and bmp
    old=HGDIOBJ(g.SelectObject(dst,bmp))
    try:
        assert old
        assert u.PrintWindow(h,dst,3)
    finally:
        g.SelectObject(dst,old)
        g.DeleteObject(bmp)
        g.DeleteDC(dst)
        u.ReleaseDC(h,dc)


def measure(probe,*,wake=False):
    if not __debug__:
        raise ValueError('checks required')
    root=tk.Tk()
    root.withdraw()
    root.geometry('800x480')
    canvas=tk.Canvas(root,width=800,height=480,highlightthickness=0)
    canvas.pack()
    item=canvas.create_image(0,0,anchor='nw')
    root.update_idletasks()
    c.windll.user32.GetParent.restype=HWND
    owner=c.windll.user32.GetParent(HWND(root.winfo_id()))
    assert owner
    messages=Present()
    picture=None
    failure=[]
    timings=[]
    finish=Event()
    samples=[]
    def observe():
        try:
            for i in range(12):
                if finish.wait(.57):
                    break
                start=monotonic()
                if probe:
                    capture(owner)
                timings.append(round((monotonic()-start)*1000,3))
        except Exception as err:
            failure.append(err)
    def produce():
        for raw in sequence(100):
            if finish.wait(.1):
                return
            messages.put(('frame',(raw,monotonic())))
        messages.put(('end',None))
    def drain():
        nonlocal picture
        try:
            while True:
                name,data=messages.get_nowait()
                if name=='end':
                    root.after_cancel(timer)
                    root.destroy()
                    return
                raw,at=data
                image=Image.frombytes('RGB',(800,480),memoryview(raw)[15:])
                picture=upload_picture(canvas,picture,image)
                canvas.itemconfigure(item,image=picture)
                assert root.tk.call(str(picture),'data','-format','ppm')==raw
                messages.drew(at)
                samples.append(monotonic())
        except Empty:
            return
    workers=[Thread(target=f) for f in (observe,produce)]
    timer=root.after(22500,root.destroy)
    try:
        for t in workers:
            t.start()
        messages.loop(root,drain,wake=wake)
    finally:
        finish.set()
        for t in workers:
            t.join()
        messages.close()
    if failure:
        raise failure[0]
    assert len(timings)==12 and len(samples)>1 and messages.report()[0]==100
    return dict(wake=wake,capture=probe,peak_call_ms=max(timings),counters=messages.report(),
                stall=messages.stall_report(),max_gap_ms=round(max(b-a for a,b in zip(samples,samples[1:]))*1000,3))


if __name__=='__main__':
    for wake in False,True:
        for probe in False,True:
            print(json.dumps(measure(probe,wake=wake)),flush=True)
