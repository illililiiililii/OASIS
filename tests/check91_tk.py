"""Tk upload latency and full pixel parity. Uses only public guest fixtures in a hidden window."""
from pathlib import Path
import json
import tkinter as tk
from time import perf_counter_ns
from statistics import median
from PIL import Image, ImageTk
from oasis90_drive import upload_picture

ROOT = Path(__file__).resolve().parents[1] / 'docs/research/gd13my-hardware-acceleration/oasis90'


def compare():
    if not __debug__:
        raise ValueError('checks required')
    root=tk.Tk()
    root.withdraw()
    canvas=tk.Canvas(root,width=800,height=480)
    slot=canvas.create_image(0,0,anchor='nw')
    try:
        fixtures=[]
        for name in ('open-fm','station','camera','return-home'):
            with Image.open(ROOT/(name+'.png')) as im:
                assert im.size==(800,480)
                fixtures.append(im.convert('RGB').tobytes())
        fixtures.extend([bytes(1152000), bytes(1151999)+b'\x01'])
        result={}
        prior=[None,None]
        for size in ((800,480),(1000,600)):
            times=[[],[]]
            for i in range(24):
                raw=fixtures[i%len(fixtures)]
                for k in ((1,0) if i%2 else (0,1)):
                    begin=perf_counter_ns()
                    frame=Image.frombytes('RGB',(800,480),memoryview(raw))
                    scaled=frame if size==frame.size else frame.resize(size,Image.Resampling.BILINEAR)
                    prior[k]=(ImageTk.PhotoImage(scaled,master=root) if k==0 else
                              upload_picture(canvas,prior[k],scaled))
                    canvas.itemconfigure(slot,image=prior[k])
                    root.update_idletasks()
                    elapsed=perf_counter_ns()-begin
                    assert ImageTk.getimage(prior[k]).convert('RGB').tobytes()==scaled.tobytes()
                    if i>=2:
                        times[k].append(elapsed)
            result[str(size)]=dict(checked=48,median_ms=[round(median(t)/1e6,4) for t in times])
        return result
    finally:
        root.destroy()


if __name__=='__main__':
    print(json.dumps(compare(),indent=2))
