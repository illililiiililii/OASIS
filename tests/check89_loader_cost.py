"""Attribute gFile windows to actual MMC command starts. No speculative hit timing."""
from bisect import bisect_left
from hashlib import sha256
import json, sys
from check89_live import ROOT,lab
from check89_gc_report import report,DOC

OUT=DOC/'oasis89'


def costs(tag):
    if not __debug__:
        raise ValueError("assertions required")
    g=report(tag)
    assert g['version']==2
    root=ROOT/tag
    raw=(root/'mmc89.json').read_bytes()
    mmc=json.loads(raw)
    ticks=[s[0] for s in mmc]
    assert ticks==sorted(ticks)
    r=g['request']
    rec=json.loads((OUT/(tag+'-seek.json')).read_bytes())
    case=json.loads((OUT/(tag+'.json')).read_bytes())
    assert rec['ticks']==g['full']['tick'] and r==case['request']
    assert case['completion']['navi_ready_at_R'] and len(mmc)==case['completion']['reads']
    first=lab.DISK_START_LBA+2048+3072
    def window(a,b):
        span=mmc[bisect_left(ticks,a):bisect_left(ticks,b)]
        fat=[t-r for t,z,n,k,h in span if first<=z<first+9216]
        body=[t-r for t,z,n,k,h in span if k]
        for t,z,n,k,h in span:
            assert n>=1 and n>=k>=0 and h>=0
            if z<first+9216 and z+n>first:
                assert first<=z<=z+n-1<first+9216 and k==0
        return dict(total_ticks=b-a,requests=len(span),host_ns=sum(m[-1] for m in span),
                    fat=sum(n for t,z,n,k,h in span if first<=z<first+9216),
                    rb=sum(k for t,z,n,k,h in span),
                    fat_edges=[fat[0],fat[-1]] if fat else None,
                    rb_edges=[body[0],body[-1]] if body else None)
    all_r=window(r,r+rec['ticks'])
    assert [all_r[k] for k in ('fat','rb','requests','host_ns')]==[
        rec[k] for k in ('fat_reads','rb_sectors','requests','mmc_host_ns')]
    before=[]
    last=0
    late=[]
    for i,kind,start,middle,end,status in json.loads((root/'gc89.json').read_bytes())['events'][1:]:
        if not middle:continue
        by={h:t for h,t,_ in middle}
        a=by['0x4f18']
        b=by['0x4fb8']
        assert last<=start<=a<=b<=end
        last=end
        v=window(a,b)
        if start<r:
            assert end<=r
            before.append((i,end-start,v))
        elif start<case['clear']:
            late.append(dict(id=i,from_tick=a-r,until=b-r,**v))
    assert [m[0] for m in before]==g['prior_image_order']
    assert sum(v for _,v,_ in before)==g['groups']['loader_ticks']
    assert [m['id'] for m in late]==[m['id'] for m in g['gear']]
    image,=[m for m in late if m['id']==674]
    # A previous picture can bring in the header (or several neighbours).
    # Match sector-by-sector rather than assuming alignment at fread entry.
    runs=json.loads((root/'input89.json').read_bytes())['runs']
    phys=[first+9216+c-2 for base,n in runs for c in range(base,base+n)]
    expected=(9473084+511)//512 if g['profile']=='slim89' else 152767
    assert len(phys)==len(set(phys))==expected
    hot=rec['records']['674']
    wanted=set(phys[hot['first']:hot['last']+1])
    seen=set()
    early=set()
    times=[]
    for tick,base,n,k,h in mmc[bisect_left(ticks,r):bisect_left(ticks,r+rec['ticks'])]:
        if not k:continue
        hits=wanted.intersection(range(base,base+n))
        if not hits:continue
        times.append(tick-r)
        if tick-r<image['from_tick']:
            early.update(hits)
        if tick-r<image['until']:
            seen.update(hits)
    assert seen==wanted and len(seen)==hot['observed_sectors']
    assert [min(times),max(times)]==hot['request_span']
    image['record_prior_sectors']=len(early)
    image['record_at_read_return']=len(seen)
    assert all(v['total_ticks']==u['header_and_body'] for v,u in zip(late,g['gear'],strict=True))
    boot={k:sum(v[k] for _,_,v in before) for k in ('total_ticks','requests','host_ns','fat','rb')}
    boot.update(loader_ticks=g['groups']['loader_ticks'],images=len(before))
    return dict(tag=tag,mmc_sha=sha256(raw).hexdigest(),loader_sha=g['source'],
                boot_reads=boot,gear=late,dma=g['dma'],finish=g['full']['tick'],
                first8=g['verdict'],seq=g['full']['seq'],returned=g['returned'])


if __name__=='__main__':
    for tag in sys.argv[1:]:
        data=costs(tag)
        path=OUT/(tag+'-windows.json')
        blob=(json.dumps(data,indent=2)+'\n').encode()
        if path.exists():assert path.read_bytes()==blob
        else:
            with path.open('xb') as f:f.write(blob)
        print(tag,data['boot_reads'],data['gear'][-1],data['first8'])
