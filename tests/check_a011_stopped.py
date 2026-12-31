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


def interrupted(folder,r,*,dry=False):
    if not __debug__:raise ValueError('strict checks required')
    _,(pcm,bus,_)=capture(folder,r)
    rows=list(verified_mixer_blocks(r,pcm,bus))
    assert len(rows)*2==len(r['saf']['edges']) and rows[-1][1]*4==len(pcm)
    assert r['tls'] and r['goodbye'] and r['restart'] and r['exit_seen']
    assert r['audio_sent']==66 and r['guide']==12 and r['video']==42
    tx=[(t,op) for t,d,ch,op,_ in r['ledger'] if d=='tx' and ch==4]
    t,=[a for ((a,k),(b,l),(c,m)) in zip(tx,tx[1:],tx[2:])
        if a==b==c and (k,l,m)==(0x8002,0x8001,0)]
    if dry:
        # Unlike a stopped DMA, this observation must include an actual
        # unfilled period and a verified SAF drain before the request.
        events=r['bus']['events']
        ticks=[e[0] for e in events if e[1] is not None and e[0]>=t]
        assert len(ticks)>=6 and ticks==sorted(set(ticks))
        assert not any(t<=e[0]<=ticks[5] and e[1] is None for e in events)
        prev=max((z for z in rows if z[4][0]<t),key=lambda z:z[4][0])
        nxt=next(z for z in rows if z[3][0]>=t)
        assert prev[1]==nxt[0] and ticks[1]<=nxt[3][0]<ticks[2]
        moves=r['saf']['transitions']
        assert all(a[0]<=b[0] for a,b in zip(moves,moves[1:]))
        assert any(m[0]==prev[4][0] and m[1]==0x3848 and m[3:]==[0,1,0,0,5] for m in moves)
        assert any(m[0]==nxt[3][0] and m[1]==0x3894 and m[3:]==[1,1,1,1,0] for m in moves)
        gap=span(rows,pcm,bus,nxt[0])
        hole,=gap['uncovered']
        assert hole['last_mix_tick']==prev[4][0] and hole['next_mix_tick']==nxt[3][0]
        # SAF writes the free side of a ping-pong buffer. The transfer
        # observed at the empty fill is still from the preceding mix.
        offset=sum(e[5] for e in events if e[1] is not None and e[0]<ticks[2])
        assert hole['first']<=offset and offset+2080==hole['first']+hole['frames']
        assert bus[offset*4:(offset+2080)*4]==bytes(8320)
        return dict(restart=t,continuous_dma=True,empty_first_interval=True,
                    drained=prev[4][0]-t,resumed=nxt[3][0]-t,**gap)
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
    if len(sys.argv)!=2 and sys.argv[1:]!=['2195','--dry']:
        raise ValueError('one recorded R12 test required')
    result=inspect(sys.argv[1],stopped=True,dry=len(sys.argv)==3)
    print(json.dumps(result,indent=2,allow_nan=False))
