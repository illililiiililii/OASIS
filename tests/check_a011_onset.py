"""Tie the existing split-guide onset to actual stock mixer output and DMA.
No playback, gain change, padding or synthetic recovery of missing samples.
"""
from hashlib import sha256
import json
from math import sqrt

from check199_capture import capture
from check207_onset import DOC,ROOT,mono,probe


def verified_mixer_blocks(r,pcm,bus):
    saf=r['saf']
    edges=saf['edges']
    assert not saf['pending'] and len({e[2] for e in edges+saf['transitions']})==1
    slots=[(e[0],e[4]) for e in r['bus']['events'] if e[1] is not None]
    assert len(slots)*8320==len(bus)
    base=min(e[3] for e in edges)
    pos=0
    for x,y in zip(edges[::2],edges[1::2],strict=True):
        assert x[1]==1 and y[1]==0 and y[0]>=x[0]
        assert x[6:9]==y[6:9]==[65536,65536,0] and x[13]==y[13]==32768
        size,digest,peak,length,out,level=y[14:]
        assert size==y[4]-x[4] and length==y[3]-x[3] and size%4==0
        assert sha256(pcm[pos:pos+size]).hexdigest()==digest
        lane,within=divmod(x[3]-base,8320)
        assert lane in (0,1) and within+length<=8320
        index=next((i for i,(t,side) in enumerate(slots) if t>=y[0] and side==lane*2080),None)
        if index is None:
            assert peak==level==0
        else:
            start=index*8320+within
            assert sha256(bus[start:start+length]).hexdigest()==out
            yield pos//4,(pos+size)//4,(start-pos)//4,x,y
        pos+=size
    return pos


def mixer_calls(r,pcm,bus):
    pos=yield from verified_mixer_blocks(r,pcm,bus)
    edges=r['saf']['edges']
    # The trace stops consuming at reset. All three captures end with
    # exactly 1,408 unconsumed silent frames. Never count these as output.
    assert pos==174592 and pcm[pos:]==bytes(5632) and edges[-1][9:13]==[0,0,0,0]


def model_window(x,y,lo,hi,origin):
    def rms(z):
        return sqrt(sum(t*t for t in z)/(hi-lo))
    ref=rms(x[lo:hi])
    relative=rms(y[lo:hi])/ref
    error=rms(y[i]-x[i]*min(2048,max(1,i-origin))/2048 for i in range(lo,hi))/ref
    return error,dict(frames=hi-lo,ms=round((hi-lo)/44.1,3),ratio=round(relative,6),
                      relative_rms_error=round(error,6))


def span(x,y,lo,hi,origin):
    error,metrics=model_window(x,y,lo,hi,origin)
    assert error<.01
    return metrics


def verify(key):
    alignment=probe(key)
    rec=json.loads((DOC/('cadence206-'+key+'.json')).read_bytes())
    root=ROOT/rec['tag']
    trace=(root/'closed89.json').read_bytes()
    r=json.loads(trace)
    periods,(pcm,bus,_)=capture(root,r)
    assert periods==24 and r['capture']['stock_media_level']==15
    first=alignment['first']
    calls=list(mixer_calls(r,pcm,bus))
    active=[row for row in calls if row[1]>first and row[0]<first+4096]
    assert all(b==c for (_,b,*_), (c,*_) in zip(active,active[1:]))
    assert active[0][0]<=first and active[-1][1]>=first+4096
    offset=alignment['frame_offset']
    assert {row[2] for row in active}=={offset-1}
    # Use only observed entry and exit counters to predict the ramp.
    lo,hi,_,before,after=active[0]
    assert before[9:11]==[2,1] and after[9:11]==[4,1] and after[11]<0
    origin=hi-after[11]-1
    assert first<origin<origin+2048<first+4096
    for a,b,_,u,v in active[1:]:
        assert u[10]==max(1,min(2048,a-origin))
        assert v[10]==max(1,min(2048,b-origin))
    assert active[-1][4][9:11]==[5,2048]
    x,y=mono(pcm),mono(bus)[offset:]
    parts=[span(x,y,a,b,origin) for a,b in ((first,origin),(origin,origin+2048),
                                             (origin+2048,first+4096))]
    assert parts[0]['ratio']<.001 and parts[2]['ratio']>.99
    ticks=[before[0],active[-1][4][0]]
    acks=[sum(ticks[0]<=t<=ticks[1] and (d,ch,op)==('rx',channel,0x8004)
              for t,d,ch,op,_ in r['ledger']) for channel in (6,3)]
    return dict(trace=sha256(trace).hexdigest(),ticks=ticks,guide_and_video_acks=acks,
                source=dict(held=parts[0],ramp=parts[1],after=parts[2],periods=periods,unconsumed_silent_frames=1408,
                            onset_ms=round((origin+2048-first)/44.1,3),
                            pairs=[[a,b,u[9:12],v[9:12],v[16],v[19]] for a,b,_,u,v in active]))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enabled checks required')
    rows={key:verify(key) for key in ('reference','first','second')}
    source=rows['reference']['source']
    assert all(row.pop('source')==source for row in rows.values())
    print(json.dumps(dict(physical=False,synthetic=True,observations=rows,**source),indent=2))
