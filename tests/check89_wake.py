"""Split AAC wake-up intervals, including preemption inside either SetEvent.

On a single core a successful wait may precede the caller's SetEvent return.
Only disjoint intervals partition marker 74..78. No thread CPU attribution.
"""
from check89_credit import OUT, ROOT, ROW, sha256, json, sys, report


def jobs(rows):
    select=[r for r in rows if r[3]==4 and r[2] in (74,110,111,112,78,79,113,11)]
    assert all(a[:2]<=b[:2] and a[1]<=b[1] for a,b in zip(select,select[1:]))
    index={k:[i for i,s in enumerate(select) if s[2]==k] for k in (74,110,111,112,78,79,113,11)}
    n=len(index[74])
    assert n and all(len(v)==n for k,v in index.items() if k!=112)
    used=set()
    result=[]
    def elapsed(a,b):return select[b][1]-select[a][1]
    for i in range(n):
        q,s,r,w,e,f,d=(index[k][i] for k in (74,110,111,78,79,113,11))
        assert q<s<r<d and s<w<e<f and e<d
        if i:
            assert index[11][i-1]<q and index[113][i-1]<w
        assert select[q][4]==select[s][4]==select[r][4]==select[w][4]==select[e][4]
        assert select[q][5]==select[s][5]+10==select[w][5]+10 and select[r][5]==1
        assert select[e][5]==select[d][4]==4096
        a,=[j for j in index[112] if s<j<w]
        assert i==0 or index[113][i-1]<a
        used.add(a)
        first=min(a,r)
        entry=dict(prepare=elapsed(q,s),in_signal=elapsed(s,first),
                   after_signal=elapsed(first,a),after_wait=elapsed(a,w))
        assert sum(entry.values())==elapsed(q,w)
        entry.update(wake=elapsed(q,w),worker_first=int(a<r),signal_span=elapsed(s,r),
                     done_span=elapsed(e,f),published_first=int(d<f),from_end=elapsed(e,d))
        result.append(entry)
    extra=sorted(set(index[112])-used)
    # Reject any unpaired wake between actual queued jobs.
    assert len(extra)<=1 and all(j>index[113][-1] for j in extra)
    return result,len(extra)


def audit(tag):
    validated=report(tag)
    folder=ROOT/tag
    trace=json.loads((folder/'closed89.json').read_bytes())
    assert trace['kind']=='retire' and trace['edge89'] in ('edge','heldedge')
    from check89_edges import PRODUCER,WORKER
    pins=trace['probes89']
    assert pins['producer']==PRODUCER and pins['worker']==WORKER
    path=folder/'stages64.bin'
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==validated['stages']
    values,tail=jobs(list(ROW.iter_unpack(raw)))
    assert len(values)==66 and pins['hits']==[66,66,66+tail,66]
    main=values[:32]+values[33:65]
    total={k:sum(r[k] for r in main) for k in main[0]}
    assert total['wake']==validated['windows']['all']['worker_wake']['total']
    assert total['from_end']==validated['windows']['all']['publication']['total']
    return dict(tag=tag,hash=validated['stages'],units='32768 Hz elapsed ticks',
                synthetic=True,probes=pins,mode=trace['edge89'],extra_final_wake=tail,
                total_64=total,jobs=values)


if __name__=='__main__':
    if not __debug__:raise ValueError('requires assertions')
    for name in sys.argv[1:]:
        r=audit(name)
        dest=OUT/(name+'-wake.json')
        data=(json.dumps(r,indent=2)+'\n').encode()
        if dest.exists():assert dest.read_bytes()==data
        else:
            with dest.open('xb') as f:f.write(data)
        print(name,r['total_64'])
