"""Partition synthetic AAC start-to-start time, leaving the STOP boundary outside."""
from hashlib import sha256
import json,sys
from check89_extent import ROOT,OUT
from check89_wire import summarize


def compute(r):
    summarize(r)
    a,g=([x for x in r['endpoint']['acked'] if x['code']==0 and x['channel']==k] for k in (4,6))
    assert [e[4] for e in r['ledger'] if e[1:4]==['rx',4,0x8004]]==['08241001']*34+['08251001']*33
    assert [e[4] for e in r['ledger'] if e[1:4]==['rx',6,0x8004]]==['082d1001']*12
    out={}
    for label,indices in [('with_prompt',range(12)),('music36',range(12,32)),
                          ('music37',range(33,65)),('all',[*range(32),*range(33,65)])]:
        rows=[]
        for j in indices:
            p=a[j]
            q=p['queued']
            first=p['fragments'][0]['first']
            last=p['fragments'][-1]['final']
            credit=p['ack']
            next_q=a[j+1]['queued']
            guide=g[j]['ack'] if j<12 else credit
            if j<12:assert g[j]['queued'][0]==q[0]
            assert next_q[0]>=max(guide[0],q[0]+656,credit[0])
            assert next_q[1]>=max(guide[1],credit[1]+20_000_000)
            rows.append((q,first,last,credit,next_q,guide))
        def split(d):
            chunks=['to_first','in_progress','after_in','after_credit']
            v={k:sum(row[i+1][d]-row[i][d] for row in rows) for i,k in enumerate(chunks)}
            v['total']=sum(t[4][d]-t[0][d] for t in rows)
            assert min(v.values())>=0 and sum(v[k] for k in chunks)==v['total']
            v['guide_inside_after_credit']=sum(max(0,t[5][d]-t[3][d]) for t in rows)
            return v
        ticks=split(0)
        wall=split(1)
        out[label]=dict(n=len(rows),ticks=ticks,wall_ns=wall,
                credits_after_guest_gate=sum(row[3][0]>=row[0][0]+656 for row in rows),
                no_post_credit_wait_ceiling=round(len(rows)*1024*32768/48000/(ticks['total']-ticks['after_credit']),4),
                media_guest_ratio=round(len(rows)*1024*32768/48000/ticks['total'],4),
                guest_wall_ratio=round(1e9*ticks['total']/32768/wall['total'],4))
    return out


def check(tag):
    if not __debug__ or not tag.startswith('mtls89p') or not tag.isalnum():
        raise ValueError('closed lab only')
    raw=(ROOT/tag/'closed89.json').read_bytes()
    r=json.loads(raw)
    assert r['pilot'] and r['tls'] and r['goodbye'] and r['exit_seen'] and r['asc']
    proof=json.loads((OUT/(tag+'-bus.json')).read_bytes())
    assert proof['flow']['trace']==sha256(raw).hexdigest()
    return dict(tag=tag,kind=r['kind'],source=sha256(raw).hexdigest(),synthetic=True,windows=compute(r))


if __name__=='__main__':
    for tag in sys.argv[1:]:
        result=check(tag)
        path=OUT/(tag+'-rounds.json')
        blob=(json.dumps(result,indent=2)+'\n').encode()
        if path.exists():assert path.read_bytes()==blob
        else:
            with path.open('xb') as f:f.write(blob)
        x=result['windows']['all']
        print(tag,x['ticks'],x['credits_after_guest_gate'],x['media_guest_ratio'],
              x['no_post_credit_wait_ceiling'],x['guest_wall_ratio'])
