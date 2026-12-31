"""Separate driver zeros, uncovered DMA frames and gain restart on a synthetic rejoin.
No timing interpolation, threshold-based silence or inferred acoustic output.
"""
from hashlib import sha256
import json
import sys

from check_a011_mix_ramps import ROOT,TAG,TAGS,reference,capture,verified_mixer_blocks
from check_a011_controls import TRIALS,R8,R11,IDLE_R8,receipts,summary


def zeros(data,at):
    if len(data)%4 or not 0<=at<len(data)//4:
        raise ValueError('missing stereo frame')
    def silent(i):
        return data[4*i:4*i+4]==bytes(4)
    if not silent(at):
        return at,at
    a=b=at
    while a and silent(a-1):a-=1
    while b<len(data)//4 and silent(b):b+=1
    if not a or b==len(data)//4:
        raise ValueError('unbounded silent run')
    return a,b


def span(rows,pcm,bus,anchor):
    left,right=zeros(pcm,anchor)
    if left==right:
        raise ValueError('different restart signal, review alignment')
    # Anchor in actual mapped output. Do not add the measured filter lag
    # to both endpoints. Quantisation may move these independently.
    active=[row for row in rows if row[0]<right and row[1]>left]
    assert all(y[17]==4*(b-a) for a,b,d,x,y in active)
    pivot,=[offset for a,b,offset,*_ in active if a<=anchor<b]
    begin,end=zeros(bus,anchor+pivot)
    assert begin<end
    holes=[]
    for prev,nxt in zip(active,active[1:]):
        a,b,d,x,y=prev
        c,_,f,_,_=nxt
        assert b==c and d<=f
        if d==f:continue
        lo=b+d
        hi=c+f
        assert begin<=lo<hi<=end and bus[4*lo:4*hi]==bytes(4*(hi-lo))
        holes.append(dict(first=lo,frames=hi-lo,last_mix_tick=y[0],next_mix_tick=nxt[3][0]))
    source=right-left
    output=end-begin
    added=sum(h['frames'] for h in holes)
    return dict(driver=[left,right],dma=[begin,end],driver_frames=source,dma_frames=output,
                uncovered=holes,uncovered_frames=added,boundary_delta=output-source-added,
                driver_ms=round(source/44.1,3),dma_ms=round(output/44.1,3),
                uncovered_ms=round(added/44.1,3))


def measure(folder,r):
    _,(pcm,bus,_)=capture(folder,r)
    rows=list(verified_mixer_blocks(r,pcm,bus))
    assert len(rows)*2==len(r['saf']['edges']) and rows[-1][1]*4==len(pcm)
    assert r['tls'] and r['goodbye'] and r['restart'] and r['exit_seen']
    assert r['audio_sent']==66 and r['guide']==12 and r['video']==42
    tx=[(t,op) for t,d,ch,op,_ in r['ledger'] if d=='tx' and ch==4]
    restart,=[t for ((t,k),(u,l),(v,m)) in zip(tx,tx[1:],tx[2:])
              if t==u==v and (k,l,m)==(0x8002,0x8001,0)]
    ticks=[e[0] for e in r['bus']['events'] if e[1] is not None and e[0]>=restart]
    assert len(ticks)>=6 and ticks==sorted(set(ticks))
    assert not any(restart<=e[0]<=ticks[5] and e[1] is None for e in r['bus']['events'])
    # First whole driver block after the first partially consumed block
    # in the next SAF fill. Both recordings meet the same boundary.
    window=[row for row in rows if ticks[0]<=row[3][0]<ticks[1]]
    first=next(row for row in window if row[1]-row[0]==1024)
    anchor=first[1]
    result=span(rows,pcm,bus,anchor)
    moves=r['saf']['transitions']
    assert all(a[0]<=b[0] for a,b in zip(moves,moves[1:]))
    drained=[x[0] for x in moves if ticks[0]<=x[0]<ticks[3] and
             x[1]==0x3848 and x[3:]==[0,1,0,0,5]]
    resumed=[x[0] for x in moves if ticks[0]<=x[0]<ticks[3] and
             x[1]==0x3894 and x[3:]==[1,1,1,1,0]]
    fades=[x[0] for a,b,d,x,y in rows if ticks[0]<=x[0]<ticks[5] and
           x[9:11]==[2,1] and y[9]==4 and y[11]<0]
    assert len(drained)==len(resumed)==len(fades)==len(result['uncovered'])
    for dry,up,fade,h in zip(drained,resumed,fades,result['uncovered'],strict=True):
        assert h['last_mix_tick']<=dry<up<=h['next_mix_tick']<fade
    return dict(restart=restart,anchor=anchor,drained=drained,resumed=resumed,fade=fades,**result)


def review(version):
    if not __debug__ or version not in (R8,R11):
        raise ValueError('checked recording only')
    if version==R8:
        baseline=reference('r8-overlap')['cases']
    else:
        from check_a011_tuner import audit
        from check_a011_controls import audit_menu
        audit_menu(version)
        audit(version)
        baseline=None
    trials=(TRIALS[version][1],IDLE_R8 if version==R8 else TRIALS[version][2])
    result=[]
    for i,(tag,number) in enumerate(zip((TAGS[64],TAG),trials,strict=True)):
        folder=ROOT/(tag+number)
        assert folder.resolve(strict=True)==folder
        raw=(folder/'closed89.json').read_bytes()
        digest=sha256(raw).hexdigest()
        r=json.loads(raw)
        if baseline:
            assert baseline[i]['trial']==number and baseline[i]['closed']==digest
        else:
            assert r['renderer']==summary(receipts(version))
        result.append(dict(trial=number,closed=digest,**measure(folder,r)))
    if version==R8:
        assert [(c['anchor'],c['driver_frames'],c['dma_frames'],c['uncovered_frames']) for c in result]==[
            (61440,5259,8268,3008),(61440,6425,6424,0)]
    return dict(version=version,synthetic=True,physical=False,frequency=44100,cases=result)


if __name__=='__main__':
    if sys.argv[1:] not in (['--r8'],['--r11']):raise ValueError('select a capture')
    print(json.dumps(review(R11 if sys.argv[1]=='--r11' else R8),indent=2))
