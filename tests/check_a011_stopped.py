"""Characterize a failed continuous DMA test. Never join time across a stop."""
import json
import sys

from check_a011_rejoin_gap import capture,verified_mixer_blocks,span


def boundary(events,periods,tick):
    # No inference from adjacent bytes across a period change.
    if not events or sum(periods)!=2080*sum(e[1] is not None for e in events):
        raise ValueError('unverified DMA period sizes')
    if any(a[0]>b[0] for a,b in zip(events,events[1:])):
        raise ValueError('unordered DMA')
    samples=[e[0] for e in events if e[1] is not None and e[0]>=tick]
    if len(samples)<6:
        raise ValueError('missing DMA after restart')
    stops=[i for i,e in enumerate(events) if e[1] is None and tick<=e[0]<=samples[5]]
    if len(stops)!=1:
        raise ValueError('exactly one DMA stop required')
    i,=stops
    if not i or events[i-1][1] is None or events[i+1][1] is None:
        raise ValueError('missing transfer around stop')
    n=sum(e[1] is None for e in events[:i])+1
    pos=sum(periods[:n])
    if pos!=2080*(i+1-n) or not tick<events[i-1][0]<events[i][0]<events[i+1][0]:
        raise ValueError('DMA stop boundary mismatch')
    return pos,events[i-1][0],events[i][0],events[i+1][0]


def interrupted(folder,r):
    if not __debug__:raise ValueError('strict checks required')
    _,(pcm,bus,_)=capture(folder,r)
    rows=list(verified_mixer_blocks(r,pcm,bus))
    assert len(rows)*2==len(r['saf']['edges']) and rows[-1][1]*4==len(pcm)
    assert r['tls'] and r['goodbye'] and r['restart'] and r['exit_seen']
    assert r['audio_sent']==66 and r['guide']==12 and r['video']==42
    tx=[(t,op) for t,d,ch,op,_ in r['ledger'] if d=='tx' and ch==4]
    t,=[a for ((a,k),(b,l),(c,m)) in zip(tx,tx[1:],tx[2:])
        if a==b==c and (k,l,m)==(0x8002,0x8001,0)]
    pos,last,stop,first=boundary(r['bus']['events'],r['capture']['dma_periods'],t)
    # Anchor inside the first mapped block submitted after the stop.
    anchor=next(a for a,b,d,x,y in rows if stop<x[0]<first and b-a==1024 and a+d==pos)
    gap=span(rows,pcm,bus,anchor)
    lo,hi=gap['dma']
    assert lo<pos<hi and hi-lo==gap['dma_frames']
    assert not any(bus[4*lo:4*pos]) and not any(bus[4*pos:4*hi])
    # The sample count is valid, but interpolating or summing elapsed time
    # across the restart is not. Retain both sides separately.
    del gap['dma_ms']
    return dict(restart=t,continuous_dma=False,last_transfer=last-t,stop=stop-t,
                next_transfer=first-t,dma_split=pos,zero_frames_by_period=[pos-lo,hi-pos],
                **gap)


if __name__=='__main__':
    from check_a011_restart_receipt import inspect
    if len(sys.argv)!=2:raise ValueError('one recorded R12 test required')
    result=inspect(sys.argv[1],stopped=True)
    print(json.dumps(result,indent=2,allow_nan=False))
