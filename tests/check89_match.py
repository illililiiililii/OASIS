"""Synthetic local AAC only. Keep absences, repeats and discontinuities visible."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import sys
import json
from hashlib import sha256
from pathlib import Path
from statistics import median
import av
import numpy as np
import wave
from check89_pilot import source, pin, clips
from check89_mix import study
from check89_extent import ROOT,OUT


def reference(session,*,priming=False):
    codec=av.CodecContext.create('aac_fixed','r')
    codec.extradata=bytes([17,144])
    arrays=[]
    for au in source(session):
        frame,=codec.decode(av.Packet(au))
        assert frame.samples==1024 and frame.format.name=='s32p'
        arrays.append(frame.to_ndarray().astype(np.float64)/65536)
    assert len(arrays)==33
    # Source frame 0 starts after the single priming packet. Use only
    # the 32 actual input frames as landmarks, never score the priming AU.
    l,r=np.concatenate(arrays if priming else arrays[1:],axis=1)
    return l-r


def templates(rate):
    out=[]
    assert rate in (44100,48000)
    for session in (36,37):
        x=reference(session)
        base=np.arange(len(x))
        pos=np.arange(round(192*rate/48000))*48000/rate
        for i in range(128):
            # Central 4 ms of each quarter. The search tolerates a gap
            # anywhere between landmarks, but reports it in the positions.
            out.append(np.interp(pos+256*i+32,base,x))
    return np.array(out)


def difference(pcm):
    if not 4<=len(pcm)<=48000*4*20 or len(pcm)%4:
        raise ValueError('expected a bounded stereo probe')
    l,r=np.frombuffer(pcm,dtype='<i2').reshape(-1,2).astype(float).T
    return l-r


def match(samples,probes,rate):
    # A first difference reduces correlation with the two continuous
    # pilots. The mid-only 1200 Hz prompt cancels in L-R.
    x=np.diff(samples)
    m=probes.shape[1]-1
    assert len(x)>=m
    ep=np.concatenate(([0.],np.cumsum(x*x)))
    norm=1/np.sqrt(np.maximum(ep[m:]-ep[:-m],m*16.))
    near=round(256*rate/48000)
    hits=[]
    for y in probes:
        a=np.diff(y)
        scale=np.linalg.norm(a)
        if scale<1:raise ValueError('bad template')
        scores=np.correlate(x,a/scale,mode='valid')*norm
        pos=int(scores.argmax())
        level=float(scores[pos])
        scores[max(0,pos-near//2):pos+near//2+1]=0
        second=int(scores.argmax())
        ambiguous=scores[second]>=.55
        hits.append((pos if level>=.55 else None,round(level,4),second if ambiguous else None))
    return hits


def stats(hits,rate):
    pos=[p for p,_,_ in hits]
    found=[(i,p) for i,p in enumerate(pos) if p is not None]
    non_ordered=[j for (i,a),(j,b) in zip(found,found[1:]) if b<=a]
    gaps=[(j,b-a) for (i,a),(j,b) in zip(found,found[1:])
          if j==i+1 and j!=128 and abs((b-a)-256*rate/48000)>4]
    return dict(rate=rate,landmarks=[sum(p is not None for p in pos[i:i+128]) for i in (0,128)],
                lowest=min(h[1] for h in hits),median=median(h[1] for h in hits),
                positions=pos,missing=[i for i,p in enumerate(pos) if p is None],
                multiple=[(i,h[2]) for i,h in enumerate(hits) if h[2] is not None],
                order_conflicts=non_ordered,spacing_anomalies=gaps)


def analyze(tag):
    assert __debug__ and tag.startswith('mtls89p') and tag.isalnum()
    summary=study(tag)
    folder=ROOT/tag
    r=json.loads((folder/'closed89.json').read_bytes())
    assert r['pilot']=={str(i):pin(clips(i)) for i in (36,37)}
    pre=(folder/'pilot44100.pcm').read_bytes()
    assert [44100,len(pre),sha256(pre).hexdigest()]==r['wave_pcm'][0]
    with wave.open(str(folder/'synthetic.wav'),'rb') as f:
        assert f.getparams()[:3]==(2,2,48000)
        post=f.readframes(f.getnframes())
    result={}
    for name,raw,rate in [('driver',pre,44100),('sink',post,48000)]:
        result[name]=stats(match(difference(raw),templates(rate),rate),rate)
        result[name]['pcm_sha256']=sha256(raw).hexdigest()
    probes=r['surfaces']
    assert len(probes)==42
    ack=[x['ack'][0] for x in r['endpoint']['acked'] if x['channel']==3]
    assert all(i['n']==j+1 and i['tick']==t for j,(i,t) in enumerate(zip(probes,ack,strict=True)))
    result.update(ack_lcd=dict(count=len(probes),distinct=len(set(i.get('sha256') for i in probes)),
                                missed=[i for i in probes if not i['ok']],ns=sum(i['ns'] for i in probes),
                                ordered_digest=sha256(json.dumps([i.get('sha256') for i in probes]).encode()).hexdigest()),
                  fingerprints=r['pilot'],flow=summary)
    return result


if __name__=='__main__':
    for tag in sys.argv[1:]:
        result=analyze(tag)
        print(tag,result['ack_lcd']['distinct'],len(result['ack_lcd']['missed']))
        for n in ('driver','sink'):
            i=result[n]
            print(n,i['landmarks'],i['lowest'],i['median'],
                  *(len(i[v]) for v in ('multiple','order_conflicts','spacing_anomalies')))
        blob=(json.dumps(result,indent=2)+'\n').encode()
        out=OUT/(tag+'-coverage.json')
        if out.exists():assert out.read_bytes()==blob
        else:
            with out.open('xb') as fd:fd.write(blob)
