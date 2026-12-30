"""Split accepted guidance delay using the retained test clocks only."""
import json
from check123_blocks import ROOT,CANDIDATE,ROW,compare


def split(name,case):
    path=ROOT/name
    raw=json.loads((path/'closed89.json').read_bytes())
    rows=list(ROW.iter_unpack((path/'stages64.bin').read_bytes()))
    blocks=[p for p in raw['endpoint']['acked'] if p['channel']==6]
    assert len(blocks)==case['submitted']==12
    pairs={}
    waits=[]
    for _,tick,kind,ch,fast,code,_,_ in rows:
        if kind==66:
            assert ch not in pairs
            pairs[ch]=(tick,fast)
        elif kind==67:
            start,f=pairs.pop(ch)
            assert start<=tick and fast==f
            waits.append((start,tick,ch))
    assert not pairs
    result=[]
    for i,p in enumerate(blocks):
        q=p['queued'][0]
        first=p['fragments'][0]['first'][0]
        end=p['fragments'][-1]['final'][0]
        ack=p['ack'][0]
        events=[(tick,kind,ch,code,n) for _,tick,kind,ch,code,n,_,_ in rows if q<=tick<=ack]
        receive,=[t for t,k,ch,c,n in events if (k,ch,c,n)==(1,6,0,650)]
        enter,=[t for t,k,ch,c,n in events if (k,ch,c,n)==(72,4,0,3840)]
        done,=[t for t,k,ch,c,n in events if (k,ch,c,n)==(73,4,0,3840)]
        origin=blocks[0]['queued'][0]
        assert [q-origin,done-origin,ack-origin]==[case[k][i] for k in ('packets','writes','credits')]
        cuts=[q,first,end,receive,enter,done,ack]
        assert cuts==sorted(cuts)
        costs=[b-a for a,b in zip(cuts,cuts[1:])]
        spans=sorted((max(a,receive),min(b,enter),c) for a,b,c in waits if a<enter and b>receive)
        assert all(a[1]<=b[0] for a,b in zip(spans,spans[1:]))
        incoming=sum(b-a for a,b,c in spans if c==1)
        outgoing=sum(b-a for a,b,c in spans if c==2)
        assert incoming+outgoing<=costs[3]
        video=[t for t,k,ch,c,n in events if k==2 and ch==3 and c==32772 and receive<=t<=enter]
        def ms(t):return round(t*1000/32768,3)
        result.append(dict(index=i+1,ticks=costs,total_ms=ms(ack-q),before_write_ms=ms(costs[3]),
                           in_wait_ms=ms(incoming),out_wait_ms=ms(outgoing),
                           other_before_write_ms=ms(costs[3]-incoming-outgoing),video_acks=len(video),
                           write_ms=ms(costs[4])))
    return result


if __name__=='__main__':
    if not __debug__:raise ValueError('full accounting required')
    data=compare('1',True)
    print(json.dumps(dict(physical=False,synthetic=True,hz=32768,
        ticks_order=['queue','transfer','dispatch','before_write','wave_write','credit_return'],
        ordered=split(CANDIDATE+'1',data['ordered_control']),
        prime=split(CANDIDATE+'Prime1',data['candidate'])),indent=2))
