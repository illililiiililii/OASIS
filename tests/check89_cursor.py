"""Locate the initial primary copy against the original 8 DMA and IRQ pairs."""
from hashlib import sha256
from pathlib import Path
from collections import Counter
import json
import sys
from check89_camera import ROOT,DOC,explain


def position(row):
    pc=row['pc']
    r=row['registers']
    assert r[5:6]==[1600] and r[7:9]==[0,1600] and 1<=r[9]<=480
    assert row['lr']==0xc08ea13c
    nextrow=480-r[9]
    if pc==0xc08ea168:
        assert 1<=r[2]<=25
        col=1600-64*r[2]
    elif pc in (0xc08ea130,0xc08e9ef0,0xc08e9efc,0xc08ea13c):
        # MOV r0,r6 / MOV r1,r8 / BL 9ef0 prefetches before either
        # row pointer advances. At ADD r1,r0,r1 the arguments are live.
        if pc==0xc08e9ef0:
            assert r[0]==r[6] and r[1]==1600
        col=0
    elif pc in (0xc08ea1dc,0xc08ea1b4):
        col=1600
    else:
        raise ValueError('unknown register semantics',hex(pc))
    dy=nextrow*3200+col
    sy=nextrow*1600+col
    assert row['dst']==0x84000000+dy
    return sy,r[4]-dy,r[6]-sy


def report(tag):
    assert __debug__ and tag.isalnum() and tag.startswith('compare89cursor')
    p=ROOT/tag
    result=explain(p)
    raw=(p/'draw89.json').read_bytes()
    rows=json.loads(raw)
    begin,end=[x for x in rows if x.get('pc') in ('0x790e0','0x79104')]
    assert begin['thread']==end['thread']
    obs=[x for x in rows if x['kind']=='cursor']
    calls=[x for x in obs if x['edge']=='service']
    samples=[x for x in calls if 'registers' in x]
    assert len(samples)>=2 and all(x['thread']==begin['thread'] for x in samples)
    spans=[position(x) for x in samples]
    (dst,src),=set(x[1:] for x in spans)
    assert all(a[0]<=b[0] for a,b in zip(spans,spans[1:]))
    assert all(begin['tick']<=x['tick']<=end['tick'] for x in calls)
    assert all(a['units']<=b['units'] for a,b in zip(calls,calls[1:]))
    assert spans[0][0]<spans[-1][0]
    camera=[x for x in obs if x['edge']=='camera']
    seen=[e for e in map(json.loads,(p/'rear86.jsonl').read_bytes().splitlines())
          if e['event']=='camera75']
    checks=[]
    for x,y in zip(camera,seen[:len(camera)],strict=True):
        assert x['tick']==y['ticks'] and x['frame']==y['seq']
        if x['copy']:
            a=[0]+[v[0] for v,z in zip(spans,samples) if z['units']<x['units']]
            b=[v[0] for v,z in zip(spans,samples) if z['units']>x['units']]+[768000]
            checks.append(dict(seq=y['seq'],edge=y['edge'],pc=hex(x['pc']),keys=y['keys'],
                               lo=a[-1],hi=b[0]))
    base=result['request']
    return dict(source=tag,profile=result['profile'],pins=json.loads((p/'input89.json').read_bytes())['pins'],
                trace=sha256(raw).hexdigest(),front=result['hash'],first8=result['first8'],pairs=result['pairs'],
                full=result['full'],returned=result['returned'],elapsed=result['completion']['wall_ns'],
                service_points=len(calls),owner=begin['thread'],copy_points=len(samples),
                other_thread_points=sum(x['thread']!=begin['thread'] for x in calls),
                copy_code=dict(Counter(hex(x['pc']) for x in samples)),
                call=[begin['tick']-base,end['tick']-base],
                ddi=[samples[0]['tick']-base,samples[-1]['tick']-base],
                progress_bytes=[spans[0][0],spans[-1][0]],virtual=[hex(dst),hex(src)],
                physical_base='0x84000000',pitch=[3200,1600],edges_in_call=checks,
                around=[[x['seq'],x['edge'],x['tick75']-base,x['keys']] for x in seen
                        if begin['tick']-3500<=x['tick75']<=end['tick']+3500])


if __name__=='__main__':
    for tag in sys.argv[1:]:
        obj=report(tag)
        print(obj['first8'],obj['full'],obj['progress_bytes'],obj['edges_in_call'])
        data=(json.dumps(obj,indent=2)+'\n').encode()
        f=DOC/'oasis89'/(tag+'.json')
        if f.exists():assert f.read_bytes()==data
        else:
            with f.open('xb') as fd:fd.write(data)
