"""Check only the numeric desktop observations. No location, media or device ids."""
from itertools import pairwise
import json
from statistics import mean

from check92_pair import ledger, WORK


def report():
    data=ledger(10)
    samples=list(map(json.loads,(WORK/'monitor10ce.out').read_bytes().splitlines()))
    assert len(samples)==12 and all(a['last']==b['first'] for a,b in pairwise(samples))
    lo,hi=samples[0]['first'],samples[-1]['last']
    window=[v for t,v in data.items() if lo<=t<=hi]
    first,last=window[0],window[-1]
    assert first[0]==lo and last[0]==hi and len(window)==25
    gaps=[round(b[0]-a[0],3) for a,b in pairwise(window)]
    assert min(gaps)>0 and max(gaps)<6
    assert all(r[9:]==[1,1,1,0,0,183040,0,68,0] and r[2]==first[2] for r in window)
    for s in samples:
        a,b=data[s['first']],data[s['last']]
        assert s['affinity']==list(range(12)) and s['touch']==first[2]
        assert len(s['pc'])==12 and all(0<=v<=100 for v in s['pc'])
        assert s['lcd']==b[4]-a[4] and s['ticks']==b[1]-a[1]
        assert s['rate']==round(s['ticks']/32768/(b[0]-a[0]),4)
        assert 0<s['top_pct']<=s['cpu_pct']
    span=hi-lo
    def avg(key):
        return round(mean(r[key] for r in samples),3)
    def bounds(key):
        return [fn(r[key] for r in samples) for fn in (min,max)]
    return dict(start=lo,end=hi,elapsed_s=round(span,3),rate=round((last[1]-first[1])/32768/span,5),
                lcd=int(last[4]-first[4]),per_s=round((last[4]-first[4])/span,3),
                max_interval_s=max(gaps),cpu_pct=avg('cpu_pct'),top_pct=avg('top_pct'),
                rss_mib=bounds('rss'),threads=bounds('threads'),handles=bounds('handles'),
                logical_cpu_pct=[round(mean(r['pc'][i] for r in samples),2) for i in range(12)],
                samples=samples)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checked data required')
    print(json.dumps(report(),allow_nan=False,indent=2))
