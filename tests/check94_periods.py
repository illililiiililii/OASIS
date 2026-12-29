"""Inspect coincident peak flags close to an audio device period, without recording audio."""
import json
import sys
from time import monotonic,sleep,time

from oasis91_meter import ROOT,snapshot
from oasis92_levels import locate,open_meters,current,signals,timeline


def period(pair):
    import comtypes
    from pycaw.api.audioclient import IAudioClient
    ident,device,_=current(*pair)
    obj=device._dev.Activate(IAudioClient._iid_,comtypes.CLSCTX_ALL,None)
    audio=obj.QueryInterface(IAudioClient)
    default,minimum=audio.GetDevicePeriod()
    if not 0<minimum<=default<=1_000_000:
        raise ValueError('unsupported period')
    return ident,default,minimum


def observe(name,pid,seconds):
    if not __debug__ or not 3<=seconds<=240:
        raise ValueError('short read-only PC measurement')
    log=ROOT/name
    first=snapshot(log)
    owner,receiver=pair=locate(pid)
    args=owner.cmdline()
    if (args[-1]!='bt-status' or abs(owner.create_time()-log.stat().st_birthtime)>8
            or b'seed ready bt-status ' not in log.read_bytes()[:120]):
        raise ValueError('PC52 desktop required')
    key,default,minimum=period(pair)
    proof,meters=open_meters(*pair)
    if key!=proof:
        raise ValueError('endpoint changed')
    # Do not claim phase lock. Count only observations, keep real timing
    # and never replay missed samples after a late scheduler wake.
    delay=max(.01,default/10_000_000)
    print(json.dumps(dict(default_100ns=default,minimum_100ns=minimum,delay=delay)),flush=True)
    start=monotonic()
    while monotonic()-start<seconds:
        readings=[]
        at=[]
        skew=[]
        begin=time()
        for i in range(20):
            if i:
                sleep(max(0,at[-1]+delay-monotonic()))
            at.append(monotonic())
            readings.append(tuple(m.GetPeakValue() for m in meters))
            skew.append(monotonic()-at[-1])
        end=time()
        if abs((end-begin)-(at[-1]-at[0]+skew[-1]))>.01:
            raise ValueError('wall clock discontinuity')
        counts=signals(readings)
        last=snapshot(log)
        if current(*pair)[0]!=proof or any(last[k]!=first[k] for k in ('boundary','auth','closed','released')):
            raise ValueError('transition during observation')
        print(json.dumps(dict(t=last['t'],lcd=last['lcd'],video=last['pc_video'],touch=last['touch'],
                              begin=round(begin,6),end=round(end,6),
                              spacing_us=[round((b-a)*1e6) for a,b in zip(at,at[1:])],
                              read_us=round(max(skew)*1e6),states=timeline(readings),n=20,**counts),
                         allow_nan=False),flush=True)


if __name__=='__main__':
    name,pid,seconds=sys.argv[1:]
    observe(name,int(pid),int(seconds))
