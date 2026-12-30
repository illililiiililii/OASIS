"""Diagnose a split tail without granting the continuous 8 ms marker."""
import json
from check199_landmarks import np,reference,landmarks,pilot,ROOT,tag_for,capture


def split(x,hz):
    ref=reference(hz,pilot())
    n=int(.004*hz)
    # Independent diagnostic only. Keep the normal 8 ms test unchanged.
    # Reject an isolated half, any duplicate or a reversed pair.
    phase=np.arange(n)*np.pi*2400/hz
    q,_=np.linalg.qr(np.stack([np.ones(n),np.sin(phase),np.cos(phase)],axis=1))
    energy=np.concatenate(([0.],np.cumsum(x*x)))
    den=energy[n:]-energy[:-n]
    for a in q.T:
        den-=np.correlate(x,a,mode='valid')**2
    norm=np.sqrt(np.maximum(den,16.*n))
    hits=[]
    for t in (760,764):
        start=round(hz*t/1000)
        y=ref[start:start+n]
        y=y-q@(q.T@y)
        score=np.correlate(x,y/np.linalg.norm(y),mode='valid')/norm
        pos=int(score.argmax())
        peak=float(score[pos])
        score[max(0,pos-n//2):pos+n//2+1]=0
        if peak<.85 or score.max()>=.85:
            return None
        hits.append((pos,round(peak,4)))
    a,b=hits[0][0],hits[1][0]
    if b-a<n-1:return None
    return dict(matches=hits,extra_frames=b-a-n,rate=hz)


def controls(hz):
    ref=reference(hz,pilot())
    cut=round(.764*hz)
    assert split(ref,hz) and not split(ref[:cut],hz)
    assert not split(np.tile(ref,2),hz)
    assert not split(np.sin(np.arange(hz)*2400*np.pi/hz)*2200,hz)
    assert not split(np.zeros(hz),hz)
    x=np.concatenate((ref[:cut],np.zeros(280),ref[cut:]))
    assert abs(split(x,hz)['extra_frames']-280)<=1
    assert 95 in landmarks(x,hz)['missing']


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enabled checks required')
    for hz in (44100,48000):controls(hz)
    rows={}
    for key,n in [('TraceFixed','1'),('TracePacket','2'),('TraceRejoinPacket','1')]:
        root=ROOT/tag_for(key,n)
        _,streams=capture(root,json.loads((root/'closed89.json').read_bytes()))
        row={}
        for k,hz,data in zip(('driver','dma','sink'),(44100,44100,48000),streams,strict=True):
            x=np.frombuffer(data,'<i2').reshape(-1,2).mean(axis=1)
            pair=split(x,hz)
            if pair:
                (start,_),(stop,_)=pair['matches']
                stereo=np.frombuffer(data,'<i2').reshape(-1,2)
                between=stereo[start+int(.004*hz):stop]
                assert len(between)==max(0,pair['extra_frames'])
                pair['zero_stereo_frames']=int(np.count_nonzero((between==0).all(axis=1)))
            row[k]=dict(continuous95=95 not in landmarks(x,hz)['missing'],halves=pair)
        rows[key]=row
    for k in ('driver','dma','sink'):
        fixed,packet,rejoin=(r[k] for r in rows.values())
        assert not fixed['continuous95'] and fixed['halves'] is None
        assert packet['continuous95'] and packet['halves']['extra_frames']==0
        assert not rejoin['continuous95'] and rejoin['halves']['extra_frames']>0
    assert rows['TraceRejoinPacket']['sink']['halves']['zero_stereo_frames']==306
    print(json.dumps(rows,indent=2))
