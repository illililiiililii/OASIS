"""Check what was already quiet before PC level conversion. Never change playback levels."""
from hashlib import sha256
import json
from check172_signal import (ROOT,TAGS,converted,samples,pcm_bytes,wave,patterns,match,
                             difference,silence)
import numpy as np


def analyze(n):
    if not __debug__ or n not in ('1701','1702','1721','1722'):
        raise ValueError('closed restart controls only')
    folder=ROOT/(TAGS[63]+n)
    r=json.loads((folder/'closed89.json').read_bytes())
    sink=r['capture']
    bus=(folder/'bus44100.pcm').read_bytes()
    assert sha256(bus).hexdigest()==r['bus']['sha256']
    assert sink['host_level']==0.25 and sink['stock_media_level']==15
    gain=sink['host_level']*(sink['stock_media_level']/35)
    pre=b''.join(converted(bus,sink['dma_periods']))
    after=pcm_bytes(int(x*gain) for x in samples(pre))
    with wave.open(str(folder/'synthetic.wav'),'rb') as w:
        assert w.getparams()[:3]==(2,2,48000) and w.readframes(w.getnframes())==after
    start,ms=max(silence(after,48000),key=lambda a:a[1])
    size=round(ms*48)
    assert start>0 and start+size<len(after)//4 and not any(after[4*start:4*(start+size)])
    values=np.frombuffer(pre,dtype='<i2').reshape(-1,2).astype(int)
    segment=values[start:start+size]
    nz=np.any(segment!=0,axis=1)
    peak=int(np.max(np.abs(segment)))
    assert peak*gain<1
    result=[]
    for inp in (pre,after):
        # No gain or normalization beyond the original landmark test.
        table=match(difference(inp),patterns(48000)[128:140],48000)
        result.append([i+128 for i,(pos,_,_) in enumerate(table) if pos is not None])
    return dict(trial=n,home_failure=n=='1702',dma_periods=sink['dma_periods'],
                pre_level_longest_ms=max(ms for _,ms in silence(pre,48000)),
                final_longest_ms=ms,start=start,frames=size,pre_level_nonzero=int(nz.sum()),
                peak_before_level=peak,session37_first12_before=result[0],session37_first12_after=result[1])


if __name__=='__main__':
    print(json.dumps(dict(synthetic=True,physical=False,capture_reproduced=True,
                          runs=[analyze(n) for n in ('1701','1721','1702','1722')]),indent=2))
