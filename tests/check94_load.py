"""Compare PC52 while the isolated CE is busy and after that worker exits."""
from itertools import pairwise
import json
from statistics import mean

from check92_pair import ledger,WORK


def group(rows,data,active):
    assert len(rows)==12
    start,end=rows[0]['first'],rows[-1]['last']
    span=[r for t,r in data.items() if start<=t<=end]
    assert all(0<b[0]-a[0]<6 and b[4]>a[4] for a,b in pairwise(span))
    assert all(r[2]==65 and r[9:]==[1,1,1,0,0,0,0,2,0] for r in span)
    for r in rows:
        a,b=data[r['first']],data[r['last']]
        assert r['lab'] is active and r['touch']==b[2] and r['affinity']==list(range(12))
        assert len(r['pc'])==12 and all(0<=v<=100 for v in r['pc'])
        assert r['ticks']==b[1]-a[1] and r['lcd']==b[4]-a[4]
        assert r['rate']==round(r['ticks']/32768/(b[0]-a[0]),4)
        assert 0<r['top_pct']<=r['cpu_pct']
    elapsed=end-start
    def limits(key):
        return [fn(r[key] for r in rows) for fn in (min,max)]
    return dict(begin=start,end=end,seconds=round(elapsed,3),
                rate=round((span[-1][1]-span[0][1])/32768/elapsed,5),
                lcd_per_s=round((span[-1][4]-span[0][4])/elapsed,3),
                cpu_pct=round(mean(r['cpu_pct'] for r in rows),3),
                top_thread_pct=round(mean(r['top_pct'] for r in rows),3),
                system_per_logical_cpu=[round(mean(r['pc'][i] for r in rows),2) for i in range(12)],
                rss_mib=limits('rss'),threads=limits('threads'),handles=limits('handles'))


def report():
    if not __debug__:
        raise ValueError('checks required')
    rows=list(map(json.loads,(WORK/'load94.out').read_bytes().splitlines()))
    assert len(rows)==34 and not (WORK/'load94.err').stat().st_size
    assert all(a['last']==b['first'] for a,b in pairwise(rows))
    assert [r['lab'] for r in rows]==[True]*14+[False]*20
    data=ledger(14)
    # Equal windows, omitting the worker exit, camera proof and adjacent samples.
    return dict(guest='PC52 carry93',paired=False,ignored_middle=len(rows)-24,
                with_camera=group(rows[:12],data,True),without_camera=group(rows[-12:],data,False))


if __name__=='__main__':
    print(json.dumps(report(),allow_nan=False,indent=2))
