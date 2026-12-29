"""Read only Windows peak meters for one existing CE desktop and one A2DP sink.
Never record audio, device names, session identifiers or another app's session.
"""
import json
from pathlib import Path
import sys
from time import monotonic, sleep, time

from oasis92_levels import FLOOR, signals, pick, identity, locate, open_meters, timeline, current as output_sessions


def observe(name,pid,duration,*,order=False):
    if not __debug__ or not 2<=duration<=900:
        raise ValueError('bounded foreground measurement required')
    from oasis91_meter import snapshot, ROOT
    path=ROOT/name
    first=snapshot(path)
    owner,receiver=locate(pid)
    args=owner.cmdline()
    if (owner.name().lower()!='pythonw.exe' or args[-1] not in ('bt-rows','bt-uyvy','bt-guide','bt-status') or
            Path(args[-2]).name!='oasis90_drive.py' or
            abs(owner.create_time()-path.stat().st_birthtime)>8 or
            ('seed ready '+args[-1]+' ').encode() not in path.read_bytes()[:120]):
        raise ValueError('desktop mismatch')
    initial,(bt,ce,master)=open_meters(owner,receiver)
    start=monotonic()
    while monotonic()-start<duration:
        before=time()
        samples=[]
        for _ in range(20):
            samples.append((bt.GetPeakValue(),ce.GetPeakValue(),master.GetPeakValue()))
            sleep(.05)
        counts=signals(samples)
        if output_sessions(owner,receiver)[0]!=initial:
            raise ValueError('endpoint or session changed')
        current=snapshot(path)
        if any(first[k]!=current[k] for k in ('boundary','auth','released','closed')):
            raise ValueError('projection changed')
        # Optional relative order for the desktop display. Keep only three signal bits.
        extra=dict(states=timeline(samples)) if order else {}
        print(json.dumps(dict(begin=round(before,3),end=round(time(),3),t=current['t'],lcd=current['lcd'],
                              video=current['pc_video'],touch=current['touch'],n=len(samples),**counts,**extra)),flush=True)


if __name__=='__main__':
    log,pid,seconds,*extra=sys.argv[1:]
    if extra not in ([],['order95']):
        raise ValueError('optional order95 only')
    observe(log,int(pid),int(seconds),order=bool(extra))
