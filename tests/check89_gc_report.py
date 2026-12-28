"""Tie AV cache misses, final DIB creation, and LCD evidence to R. No imagery exported."""
from hashlib import sha256
from collections import Counter
from pathlib import Path
import json,sys
from check89_camera import ROOT,DOC


def report(tag):
    fixed=tag.startswith('compare89sync')
    if fixed:
        from check89_sync import PROFILES,contact
        label=tag.removeprefix('compare89sync')
        if label not in PROFILES:raise ValueError('unknown input trial')
    if not __debug__ or not tag.isalnum() or not (fixed or tag.startswith('compare89gc89')):
        raise ValueError('closed trace tag')
    folder=ROOT/tag
    assert folder.resolve()==folder
    out=DOC/'oasis89'
    proof=json.loads((out/(tag+'.json')).read_bytes())
    assert proof['hash']==sha256((folder/'rear86.jsonl').read_bytes()).hexdigest()
    meta=json.loads((folder/'input89.json').read_bytes())
    assert meta['physical'] is False and meta['at']==proof['input'] in (20000000,26000000)
    if fixed:
        profile,mode,when,panel=PROFILES[label]
        assert (meta['profile'],meta['mode'],meta['at'])==(profile,mode,int(when)*1000000)
        assert meta['operator89']=='device-poll' and ('dispatcher' in meta)==(panel=='path')
        assert meta.get('exception_groups')==([3,5] if label=='Grouped' else None)
        strict=('Publish','PublishFast','Tail','RepeatFast','CacheOnly','RepeatPlain')
        preview=('CadenceFast','PublishFast','Tail','RepeatFast','CacheOnly')
        cells=('Registers','SerialCells','CadenceFast','PublishFast','Tail','RepeatFast')
        assert meta.get('uart_suffix') is (True if label=='Tail' else None)
        for key,variant in [('cp15_cells','Tables'),('scalar_cells','Scalars'),('write_cell','Writes')]:
            assert meta.get(key) is (True if label in (variant,*cells) else None)
        assert meta.get('serial_ticks')==(32768 if label in ('Serial','SerialCells','Cadence','CadenceFast',*strict) else None)
        assert meta.get('preview_ticks')==(8192 if label in ('Cadence','CadenceFast',*strict) else None)
        assert meta.get('preview_cache') is (True if label in preview else None)
        assert meta.get('strict_publication') is (True if label in strict else None)
        seq=proof['completion']['operator89']
        assert [(a,b) for a,b,_ in seq]==[('consent',contact(label)),('position',16800000),
            ('rear',proof['input']),('clear',proof['input']+1000000),
            ('observe',proof['input']+2000000),('end',proof['input']+3500000)]
        assert seq[2][2]==proof['request'] and seq[3][2]==proof['clear']
        assert all(t>=goal for _,goal,t in seq)
    data=(folder/'gc89.json').read_bytes()
    obj=json.loads(data)
    assert obj['bound'] and not obj['active'] and not obj['skipped']
    assert obj['events'][0][0]=='bind'
    version=obj.get('version',1)
    assert version in (1,2)
    calls=obj['events'][1:]
    request=proof['request']
    clear=proof['clear']
    events=[]
    groups=Counter()
    misses=[]
    for i,k,a,mid,b,rc in calls:
        # v1 stopped at MOV r0,r4, so the register at the final PC cannot be
        # used as a return code. v2 samples the following instruction instead.
        if version==2:assert rc==0
        assert b>=a and k in (1,8)
        by={s:(t,v) for s,t,v in mid}
        assert len(by)==len(mid) and [a,*[t for s,t,v in mid],b]==sorted([a,*[t for s,t,v in mid],b])
        if not mid:
            groups['hits']+=1
            continue
        assert by['0x33e8'][1]==1
        if version==2:
            assert by['0x4f18'][1]==0 and by['0x4fb8'][1]==1
        if k==8:
            assert by['0x500c'][1]==0 and i not in (177,178,674)
        else:assert '0x500c' not in by
        if a<request:
            groups['before_R']+=1
            groups['type'+str(k)]+=1
            groups['loader_ticks']+=b-a
            if k==8:
                groups['alloc_inflate_ticks']+=by['0x500c'][0]-by['0x4fdc'][0]
            misses.append((i,b-a))
            continue
        if a>=clear:
            groups['after_clear']+=1
            continue
        first=by['0x4f14'][0]
        gdi=by['0x33e8'][0]
        detail=dict(id=i,type=k,enter=a-request,seek_to_dib=gdi-first,dib_to_return=b-gdi,
                    duration=b-a,finish=b-request)
        if version==2:
            second=by['0x4f18'][0]
            body=by['0x4fb8'][0]
            detail.update(seek=second-first,header_and_body=body-second,
                          make_dib=gdi-body,copy=by['0x33fc'][0]-gdi)
        events.append(detail)
    assert events and all(e['type']==1 for e in events if e['id'] in (177,178,674))
    return dict(source=sha256(data).hexdigest(),tag=tag,version=version,profile=proof['profile'],
                verdict=proof['first8'],calls=len(calls),groups=groups,
                first_ten=sorted(misses,key=lambda x:-x[1])[:10],
                prior_image_order=[i for i,_ in misses],gear=events,
                first=proof['first_image'],full=proof['full'],request=request,
                dma=proof['bus']['dma'],returned=proof['returned'])


if __name__=='__main__':
    for tag in sys.argv[1:]:
        obj=report(tag)
        dest=DOC/'oasis89'/(tag+'-loader.json')
        raw=(json.dumps(obj,indent=2)+'\n').encode()
        if dest.exists():assert dest.read_bytes()==raw
        else:
            with dest.open('xb') as f:f.write(raw)
        print(tag,obj['groups'],obj['gear'][-1],obj['verdict'])
