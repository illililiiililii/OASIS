"""Find 8ms landmarks without inventing samples for the end of an interrupted stream."""
import json
import sys
from check89_match import np
from check199_capture import ROOT,pilot,tag_for,capture


def reference(rate,raw):
    assert rate in (44100,48000)
    src=np.frombuffer(raw,'<i2').astype(np.float64)
    assert len(src)==12288
    return np.interp(np.arange(round(len(src)*rate/16000))*16000/rate,np.arange(len(src)),src)


def landmarks(x,rate):
    base=reference(rate,pilot())
    size=int(0.008*rate)
    starts=[round(i*.008*rate) for i in range(96)]
    probes=np.stack([base[i:i+size] for i in starts])
    # Project out DC and the two phases of the 1200 Hz pilot. Use only
    # the unshared, deterministic component for normalized correlation.
    phase=np.arange(size)*np.pi*2400/rate
    basis,_=np.linalg.qr(np.stack([np.ones(size),np.cos(phase),np.sin(phase)],axis=1))
    ep=np.concatenate(([0.],np.cumsum(x*x)))
    remaining=ep[size:]-ep[:-size]
    for axis in basis.T:
        remaining-=np.correlate(x,axis,mode='valid')**2
    norm=1/np.sqrt(np.maximum(remaining,size*16.))
    table=[]
    for y in probes-(probes@basis)@basis.T:
        score=np.correlate(x,y/np.linalg.norm(y),mode='valid')*norm
        pos=int(score.argmax())
        level=float(score[pos])
        score[max(0,pos-size//2):pos+size//2+1]=0
        second=int(score.argmax())
        table.append((pos if level>=.55 else None,round(level,4),second if score[second]>=.55 else None))
    seen=[(i,p) for i,(p,_,_) in enumerate(table) if p is not None]
    return dict(rate=rate,found=len(seen),missing=[i for i,(p,_,_) in enumerate(table) if p is None],
                ambiguous=[i for i,(_,_,q) in enumerate(table) if q is not None],
                out_of_order=[j for (_,a),(j,b) in zip(seen,seen[1:]) if b<=a],
                last=[list(row) for row in table[-6:]],positions=seen)


def validate(rate):
    ref=reference(rate,pilot())
    for removed in (0,1):
        clip=ref[:round((96-removed)*rate*.008)]
        x=np.pad(clip,(rate//10,rate//10))
        r=landmarks(x,rate)
        assert not r['ambiguous'] and not r['out_of_order']
        assert r['missing']==list(range(96-removed,96)),r['missing']
    pure=2200*np.sin(np.arange(rate)*np.pi*2400/rate)
    assert not landmarks(pure,rate)['found']
    assert not landmarks(np.zeros(rate),rate)['found']


def review(profile,n):
    root=ROOT/tag_for(profile,n)
    r=json.loads((root/'closed89.json').read_bytes())
    _,streams=capture(root,r)
    result={}
    for k,rate,raw in zip(('driver','dma','sink'),(44100,44100,48000),streams,strict=True):
        stereo=np.frombuffer(raw,'<i2').reshape(-1,2)
        result[k]=landmarks(stereo.mean(axis=1),rate)
    return result


if __name__=='__main__':
    if not __debug__:raise ValueError('enabled checks required')
    if sys.argv[1:]==['validate']:
        for rate in (44100,48000):validate(rate)
        print('template controls passed')
    else:
        print(json.dumps(review(*sys.argv[1:]),indent=2))
