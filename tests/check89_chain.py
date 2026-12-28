"""Per-call proof of controller silence, gain restarts and SDMA readout, synthetic CE only."""
import sys,json
from hashlib import sha256
from check89_extent import ROOT,OUT


def verify(tag):
    if not __debug__ or not tag.startswith('mtls89p') or not tag.isalnum():raise ValueError('lab captures only')
    root=ROOT/tag
    bus=json.loads((OUT/(tag+'-bus.json')).read_bytes())
    gain=json.loads((OUT/(tag+'-gain.json')).read_bytes())
    raw=(root/'closed89.json').read_bytes()
    d=json.loads(raw)
    assert bus['flow']['trace']==sha256(raw).hexdigest() and gain['tag']==bus['tag']==tag
    pcm=(root/'pilot44100.pcm').read_bytes()
    signal=(root/'bus44100.pcm').read_bytes()
    assert d['wave_pcm']==[[44100,len(pcm),sha256(pcm).hexdigest()]]
    assert sha256(signal).hexdigest()==bus['bus_sha256']
    period=d['bus']['events']
    slots=[(e[0],e[4]) for e in period if e[1] is not None]
    assert len(slots)*8320==len(signal)
    saf=d['saf']
    assert saf['pending']==0
    edges=saf['edges']
    history=saf['transitions']
    owner,={row[2] for row in edges+history}
    assert all(row[6:9]==[65536,65536,0] and row[13]==32768 for row in edges)
    assert all(x[0]<=y[0] for rows in (edges,history) for x,y in zip(rows,rows[1:]))
    mix=min(row[3] for row in edges)
    offset=0
    ends=[]
    joined=[]
    calls=[]
    for start,end in zip(edges[::2],edges[1::2],strict=True):
        assert (start[1],end[1])==(1,0)
        rawsize,h,peak,outsize,hout,outpeak=end[14:]
        assert end[4]-start[4]==rawsize and end[3]-start[3]==outsize
        part=pcm[offset:offset+rawsize]
        assert len(part)==rawsize and sha256(part).hexdigest()==h
        lane,within=divmod(start[3]-mix,8320)
        assert lane in (0,1) and within+outsize<=8320
        next_slot=next((i for i,(t,side) in enumerate(slots) if side==2080*lane and t>=end[0]),None)
        if next_slot is None:
            assert peak==outpeak==0
            ends.append(outsize)
        else:
            pos=next_slot*8320+within
            assert sha256(signal[pos:pos+outsize]).hexdigest()==hout
            assert not ends
            calls.append((offset//4,(offset+rawsize)//4,(pos-offset)//4,start,end))
        if start[9]==2 and end[9]==4 and end[11]<0:
            joined.append(offset//4)
        offset+=rawsize
    assert offset==len(pcm)
    weak=[]
    resets=[(i,x) for i,x in enumerate(history) if x[1]==0x3848 and x[-1]==5]
    for hit in gain['shift11']:
        at=hit['driver']
        spans=[r for r in calls if r[1]>at and r[0]<at+882]
        assert spans and spans[0][0]==at and spans[-1][1]>=at+882
        assert all(x[2]+1==hit['lag'] for x in spans)
        u,e=spans[0][3:]
        assert u[5] and u[9:11]==[2,1] and e[9:11]==[4,1] and e[11]<0
        prev=[(i,x) for i,x in resets if x[0]<=u[0]]
        i,last=prev[-1]
        before=history[i-1]
        assert before[1]==0x38ac and before[3:]==[0,1,0,0,5] and last[3:]==[0,1,0,0,5]
        restart=[x for x in history[i+1:] if x[1]==0x3894 and x[0]<=u[0]][-1]
        assert restart[3:]==[1,1,1,1,0]
        weak.append(dict(block=hit['block'],input=at,matched_calls=len(spans),
                         dry_tick=last[0],restart=restart[0],nonzero_call=u[0],
                         gain_after=e[10],remaining=-e[11],peaks=hit['peaks']))
    assert len({r['dry_tick'] for r in weak})==len(weak)
    return dict(tag=tag,digest=bus['flow']['trace'],input_calls=len(edges)//2,
                output_calls=len(calls),unsent_silent_frames=sum(ends)//4,
                full_to_empty=len(resets),first_sound=joined,linked=weak)


if __name__=='__main__':
    for tag in sys.argv[1:]:
        s=verify(tag)
        print(tag,s['input_calls'],s['output_calls'],s['full_to_empty'],[k['block'] for k in s['linked']])
        p=OUT/(tag+'-chain.json')
        raw=(json.dumps(s,indent=2)+'\n').encode()
        if p.exists():assert p.read_bytes()==raw
        else:
            with p.open('xb') as f:f.write(raw)
