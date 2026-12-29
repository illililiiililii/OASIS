"""Independent 800 x 480 Tk transport A/B. No device, guest, audio or operator input."""
from hashlib import sha256
from itertools import pairwise
import json
from math import ceil
from queue import Empty
from statistics import median
from threading import Thread,Event
from time import monotonic,thread_time,sleep
import tkinter as tk

from PIL import Image
from oasis90_drive import upload_picture
from oasis94_present import Present,ViewerMessages


HEADER=b'P6\n800 480\n255\n'


def sequence(count):
    for index in range(count):
        i=index%256
        line=(bytes((i,(13*i)&255,77))*400+bytes((26,i,255-i))*400)
        raw=line*240+line[1200:]*240+line[:1200]*240
        yield HEADER+index.to_bytes(2,'little')+raw[2:]


def measure(native,*,count=144,period=.040):
    root=tk.Tk()
    root.withdraw()
    canvas=tk.Canvas(root,width=800,height=480,highlightthickness=0)
    screen=canvas.create_image(0,0,anchor='nw')
    messages=Present() if native else ViewerMessages()
    picture=None
    received=[]
    sent=[]
    done=Event()
    callback=None
    start=monotonic()
    cpu=thread_time()

    def producer():
        for i,raw in enumerate(sequence(count)):
            at=start+0.12+i*period
            sleep(max(0,at-monotonic()))
            now=monotonic()
            sent.append((i,now,sha256(raw).digest()))
            messages.put(('frame',(raw,now)))
        # Unique final state, followed by the normal end notification.
        messages.put(('end',None))
        done.set()

    def drain():
        nonlocal picture,callback
        callback=None
        try:
            while True:
                kind,data=messages.get_nowait()
                if kind=='end':
                    root.after_cancel(watchdog)
                    root.destroy()
                    return
                raw,created=data
                assert raw.startswith(HEADER) and len(raw)==1152015
                image=Image.frombytes('RGB',(800,480),memoryview(raw)[15:])
                picture=upload_picture(canvas,picture,image)
                canvas.itemconfigure(screen,image=picture)
                at=monotonic()
                if native:
                    messages.drew(created)
                i=int.from_bytes(raw[15:17],'little')
                assert sent[i][:2]==(i,created)
                # Include validation overhead in both runs, after the timestamp.
                png=root.tk.call(str(picture),'data','-format','ppm')
                assert sha256(png).digest()==sent[i][2]
                received.append((i,at,(at-created)*1000))
        except Empty:
            if not native:
                callback=root.after(16,drain)
    errors=[]
    def abort(kind,error,tb):
        errors.append(error)
        root.destroy()
    root.report_callback_exception=abort
    worker=Thread(target=producer)
    watchdog=root.after(int((count*period+15)*1000),root.destroy)
    try:
        worker.start()
        if native:
            messages.loop(root,drain)
        else:
            drain()
            root.mainloop()
    finally:
        worker.join()
        if native:
            messages.close()
    if errors:
        raise errors[0]
    assert done.is_set() and callback is None and len(sent)==count and received[-1][0]==count-1
    assert all(a[0]<b[0] for a,b in pairwise(received))
    latency=sorted(r[2] for r in received)
    elapsed=monotonic()-start
    info=messages.report() if native else None
    if native:
        assert info[:2]==(len(sent),len(received)) and info[-1]==0
    return dict(mode='event' if native else 'timer',sent=len(sent),received=len(received),
                lost=len(sent)-len(received),seconds=round(elapsed,4),tk_cpu_s=round(thread_time()-cpu,4),
                median_ms=round(median(latency),3),p95_ms=round(latency[ceil(.95*len(latency))-1],3),
                max_ms=round(latency[-1],3),max_gap_ms=round(max(b[1]-a[1] for a,b in pairwise(received))*1000,3),
                counters=info)


if __name__=='__main__':
    import gc
    if not __debug__:
        raise ValueError('checks required')
    import sys
    if sys.argv[1:] in (['event'],['timer']):
        print(json.dumps(measure(sys.argv[1]=='event',count=720,period=.25),allow_nan=False),flush=True)
        sys.exit(0)
    if sys.argv[1:]:
        raise ValueError('timer or event only')
    for flag in (False,True,True,False):
        print(json.dumps(measure(flag),allow_nan=False),flush=True)
        gc.collect()
