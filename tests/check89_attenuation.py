"""Estimate stock attenuation before the host mix, only for unique synthetic landmarks."""
from check89_bus import ROOT,OUT,sha256,json,np,sys


def check(tag):
    if not __debug__ or not tag.startswith('mtls89p') or not tag.isalnum():raise ValueError('lab tags')
    path=ROOT/tag
    bus=json.loads((OUT/(tag+'-bus.json')).read_bytes())
    raw=(path/'closed89.json').read_bytes()
    assert sha256(raw).hexdigest()==bus['flow']['trace']
    event=json.loads(raw)
    def stereo(name,pin):
        data=(path/name).read_bytes()
        assert sha256(data).hexdigest()==pin
        return np.frombuffer(data,dtype='<i2').reshape(-1,2).astype(float)
    d=stereo('pilot44100.pcm',event['wave_pcm'][0][2])
    s=stereo('bus44100.pcm',bus['bus_sha256'])
    before=bus['driver']['positions']
    after=bus['bus']['positions']
    result=[]
    for i,(a,b) in enumerate(zip(before,after,strict=True)):
        # Approximate aligned window: 64 input frames resampled + two pipeline frames.
        # Do not borrow the neighbour's offset if a marker is missing.
        if None in a or None in b:continue
        offsets=[y-x for x,y in zip(a,b,strict=True)]
        if max(offsets)-min(offsets)>1:continue
        delta=offsets[1]
        start=a[0]-61
        if start<0 or start+delta<0:continue
        u=d[start:start+882]
        v=s[start+delta:start+delta+882]
        if len(u)!=882 or len(v)!=882 or not np.any(u) or not np.any(v):continue
        dot=np.sum(u*v)
        gain=dot/np.sum(u*u)
        score=dot/(np.linalg.norm(u)*np.linalg.norm(v))
        result.append(dict(block=i,driver=start,lag=delta,gain=round(float(gain),7),
                           correlation=round(float(score),5),
                           peaks=[int(np.max(abs(x))) for x in (u,v)],
                           max_residual_at_shift11=int(np.max(abs(v-np.floor(u/2048))))))
    return dict(tag=tag,informative=len(result),
                shift11=[x for x in result if x['correlation']>=.98 and x['max_residual_at_shift11']<=1],
                results=result)


if __name__=='__main__':
    for tag in sys.argv[1:]:
        result=check(tag)
        print(tag,result['informative'],[x['block'] for x in result['shift11']])
        path=OUT/(tag+'-gain.json')
        data=(json.dumps(result,indent=2)+'\n').encode()
        if path.exists():assert path.read_bytes()==data
        else:
            with path.open('xb') as f:f.write(data)
