"""Time all synthetic AAC credits from final USB-IN byte to peer receipt.

One credit in flight. Use mark order (not just ticks, which can coincide)
to exclude configuration traffic. 78→79 includes any descheduling of LC.
"""
from hashlib import sha256
import json
from statistics import median
import sys

from check89_extent import ROOT,OUT
from check89_rounds import check as credit_check
from oasis64_stages import ROW

BANDS=('read_tail','open_record','assemble','queue','worker_wake','worker_elapsed',
       'publication','drain','seal','send')
ORDER=(68,69,1,74,78,79,11,70,71)


def split(d,marks):
    a=[x for x in d['endpoint']['acked'] if x['code']==0 and x['channel']==4]
    assert len(a)==66
    rows=[m for m in marks if m[3]==4 and m[2] in ORDER]
    data=[i for i,m in enumerate(rows) if m[2]==1 and m[4]==0]
    assert len(data)==len(a)
    results=[]
    prev=0
    for index,(packet,k) in enumerate(zip(a,data)):
        assert k>=2
        seq=rows[k-2:k+7]
        assert tuple(r[2] for r in seq)==ORDER,(index,[r[2] for r in seq])
        assert seq[2][5]==seq[3][5]==seq[4][5]+10
        assert seq[3][4]==seq[4][4]==seq[5][4]
        assert seq[5][5]==seq[6][4]==4096 and seq[7][4]==0x8004
        assert len(packet['fragments'])==1
        start=packet['fragments'][0]['final'][0]
        end=packet['ack'][0]
        assert start>=prev
        prev=end
        ticks=[start]+[x[1] for x in seq]+[end]
        assert ticks==sorted(ticks),(index,ticks)
        parts=dict(zip(BANDS,(b-a for a,b in zip(ticks,ticks[1:]))))
        assert sum(parts.values())==end-start
        results.append((parts,ticks))
    return results


def report(tag):
    c=credit_check(tag)
    d=json.loads((ROOT/tag/'closed89.json').read_bytes())
    raw=(ROOT/tag/'stages64.bin').read_bytes()
    assert sha256(raw).hexdigest()==d['stage_sha']
    marks=list(ROW.iter_unpack(raw))
    assert all(a[0]<=b[0] and a[1]<=b[1] for a,b in zip(marks,marks[1:]))
    segments=split(d,marks)
    result={}
    for label,idx in [('with_prompt',range(12)),('music36',range(12,32)),
                      ('music37',range(33,65)),('all',[*range(32),*range(33,65)]),
                      ('session_ends',[32,65])]:
        rows=[segments[i][0] for i in idx]
        stats={}
        for k in BANDS:
            times=[r[k] for r in rows]
            stats[k]=dict(total=sum(times),median=median(times),max=max(times),peak=idx[times.index(max(times))])
        if label!='session_ends':
            assert sum(r['total'] for r in stats.values())==c['windows'][label]['ticks']['after_in']
        result[label]=stats
    # Count empty completions only inside the actual scheduling gap.
    # The strict time bounds intentionally leave co-timed marks unattributed.
    empty=[m[1] for m in marks if m[2:5]==(65,1,0)]
    spans=[(t[4],t[5]) for _,t in segments]
    n=[sum(lo<x<hi for x in empty) for lo,hi in spans]
    waits=[sum(r[2:4]==(82,4) and lo<r[1]<hi for r in marks) for lo,hi in spans]
    assert sum(n)<=len(empty)
    if 'idle_requests' in d:
        assert d['idle_requests']>0 and d['pending_at_exit']==0
    return dict(tag=tag,source=c['source'],stages=d['stage_sha'],count=len(marks),
                synthetic=True,units='32768 Hz elapsed ticks',windows=result,
                all_66_jobs=dict(in_zero_session=len(empty),in_zero_during_wake=sum(n),
                    wake_spans_with_zero=sum(bool(i) for i in n),
                    wait_polls_during_wake=sum(waits),peak_empty_in_per_wake=max(n),
                    idle_in_pending=d.get('idle_requests'),pending_at_exit=d.get('pending_at_exit')))


if __name__=='__main__':
    for tag in sys.argv[1:]:
        r=report(tag)
        data=(json.dumps(r,indent=2)+'\n').encode()
        file=OUT/(tag+'-spans.json')
        if file.exists():assert file.read_bytes()==data
        else:
            with file.open('xb') as f:f.write(data)
        print(tag,[(k,v['total'],v['median'],v['max']) for k,v in r['windows']['all'].items()])
