"""Forensics on the failed boot only. Never synthesize a successful completion."""
import json
from hashlib import sha256
from check89_extent import expand, OUT, ROOT, lab, plan
from check89_camera import stock85, acquisition, match85, reconcile


def examine():
    wd=ROOT/'compare89early20'
    assert not (wd/'completion89.json').exists()
    meta=json.loads((wd/'input89.json').read_bytes())
    base=json.loads((ROOT/'compare89cuts'/'input89.json').read_bytes())
    proof=meta['layout_proof']
    for key in ('pins','at','files','trace','preference','physical','profile'):
        assert base[key]==meta[key]
    for key in ('allocation','parent_sector','before','files'):
        assert base['layout_proof'][key]==proof[key]
    assert meta['runs'][0]==base['runs'][0] and not meta['physical']
    chain=expand(meta['runs'])
    assert chain==expand(proof['after'])==plan(expand(proof['before']),meta['runs'][0][0],'early89')
    assert sorted(chain)==sorted(expand(base['runs']))
    data=(wd/'rear86.jsonl').read_bytes()
    rows=list(map(json.loads,data.splitlines()))
    t=rows[0]['ticks']
    clear,=[r for r in rows if r['event']=='clear']
    pairs=[r for r in rows if r['event']=='camera75']
    ddi=list(map(json.loads,(wd/'ddi76.jsonl').read_bytes().splitlines()))
    try:
        reconcile(ddi,t,clear['ticks'])
    except AssertionError:
        pass
    else:
        raise AssertionError('unexpected handover success')
    # This is a failed handover. Count pending events without dropping or repairing any edges.
    stores=[e for e in ddi if e['op']=='store']
    acks=[e for e in ddi if e['op']=='irq-clear']
    assert [e['frames'] for e in stores]==list(range(1,len(stores)+1))
    assert [e['irq'] for e in acks]==list(range(1,len(acks)+1))
    assert all(e['status']==256 for e in stores) and all(e['status']==0 for e in acks)
    gaps=[(a['frames'],b['frames'],a['tick'],b['tick']) for a,b in zip(acks,acks[1:])
          if b['frames']!=a['frames']+1]
    (first_n,last_n,left,right),=gaps
    assert last_n-first_n-1==len(stores)-len(acks)>0
    assert all(e['irq']==first_n for e in stores[first_n:last_n])
    dma=stores[0]['tick']-t
    assert 0<=t-meta['at']<100000 and rows[-1]['event']=='end'
    assert len(pairs)==128 and dma==pairs[0]['tick75']-t
    try:
        acquisition([rows[0],*pairs[:16],clear])
    except ValueError as e:
        verdict=str(e)
    else:
        raise AssertionError('unexpected acquisition success')
    raw=stock85()
    checks=match85(rows,raw,camera88=True,all89=True)
    assert len(checks)==len(pairs)
    full=sha256(raw).hexdigest()
    changes=[]
    for edge,irq in zip(pairs,ddi[8:8+len(pairs)],strict=True):
        assert edge['tick75']==irq['tick'] and edge['seq']==irq['frames']
        assert edge['video_number']==edge['expected']
        state=[edge['keys'],edge['primary565']==full,edge['number']==edge['expected']]
        if not changes or changes[-1][2:]!=state:
            changes.append([edge['seq'],edge['tick75']-t,*state])
    mmc=(wd/'mmc89.json').read_bytes()
    log=json.loads(mmc)
    fat=lab.DISK_START_LBA+2048+3072
    def window(a,b):
        reads=[r for r in log if a<=r[0]<b]
        indices=[s-fat for _,l,n,*_ in reads for s in range(l,l+n) if fat<=s<fat+4608]
        return dict(requests=len(reads),rb_sectors=sum(e[3] for e in reads),
                    sectors=len(indices),unique=len(set(indices))),set(indices)
    boot,_=window(0,t)
    first,seen=window(t,t+dma)
    after,_=window(t+dma,clear['ticks'])
    assert seen=={c//128 for c in chain}
    window_gap,_=window(left,right)
    return dict(tag=wd.name,completion_written=False,request=t,gate_error=verdict,
                handover='FAIL',stores=len(stores),w1c=len(acks),gap=gaps,
                reads_in_gap=window_gap,post_clear=stores[-1]['tick']-clear['ticks'],
                stop_after_clear=ddi[-4]['tick']-clear['ticks'],
                rear_sha256=sha256(data).hexdigest(),mmc_sha256=sha256(mmc).hexdigest(),
                request_to_dma=dma,changes=changes,boot=boot,before_dma=first,
                dma_to_clear=after,returned=rows[-1]['returned'])


if __name__=='__main__':
    if not __debug__: raise ValueError('enable assertions')
    evidence=examine()
    target=OUT/'coldmiss.json'
    blob=(json.dumps(evidence,indent=2)+'\n').encode()
    if target.exists():assert target.read_bytes()==blob
    else:
        with target.open('xb') as f:f.write(blob)
    print(evidence,flush=True)
