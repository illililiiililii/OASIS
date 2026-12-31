"""Read-only R13 allocation hypothesis. Compare three real transitions, predict the fourth."""
from hashlib import sha256
from io import BytesIO
import json
import sys

from check_a011_cycle import read_disk
from check_a011_lineage import audit_start,read_receipt,verify_origin,lab,R13,ORDER,HOME,require_cold
from check_a011_pair import selection,folder,read,app_files
from check_a011_readback import record
from check_a011_restore_window import PyFatBytesIOFS,MANAGER,verify_raw_chains,runs,TARGET,OWNED,END,LIMIT
from check_a011_cold_rejection import APPLIED
from check_a011_restore_window import allocate
from check_a011_paired_order import ranges
from check_a011_rear_seek import span

GAP=range(262400,264448)


def join(blocks):
    merged=[]
    for a,b in sorted(blocks):
        if not 2<=a<b<=END:raise ValueError('invalid interval')
        if merged and merged[-1][1]==a:merged[-1]=(merged[-1][0],b)
        else:
            if merged and merged[-1][1]>=a:raise ValueError('bad simulation pool')
            merged.append((a,b))
    return merged

def trial(available,cursor,prior,size,order):
    free=available.copy()
    if len(order)!=len(set(order)) or set(order)!=set(size):raise ValueError('incomplete order')
    out={}
    for p in order:
        free=join(free+prior.get(p,[]))
        if sum(b-a for a,b in free)<size[p]:return None
        free,cursor,out[p]=allocate(free,cursor,size[p])
    return out

def basis(state,order,marker,high,skip):
    files,used=state
    if marker in used or not 2<=marker<END:raise ValueError('invalid marker')
    allowed=set(range(2,LIMIT))|set(high)
    if skip:allowed.difference_update(GAP)
    held=(used|{marker,322421})
    if not (set(order)&OWNED):
        assert OWNED<=files.keys()
        held-=set(k for p in OWNED for k in files[p])
    free=ranges(allowed-held)
    prior={p:ranges(allowed.intersection(files[p])) for p in order if p in files and p!=MANAGER}
    return free,marker+1,prior

def sizes(members,order):
    return {p:len(members[p]) for p in order}

def state(js,step=None):
    with lab.hold(lab.STOCK,lab.MEDIA,js):
        disk=read_disk(js)
    count=verify_raw_chains(disk,END-2)
    if step is None:
        assert len(js)==1 and count==322418
    else:
        assert sha256(disk).hexdigest()==step['raw']['volume_sha256'] and count==step['raw']['owned']
    with PyFatBytesIOFS(BytesIO(disk)) as fs:
        used={k for k in range(2,END) if fs.fs.fat[k]}
        paths={}
        for p in fs.walk.files('/'):
            entry=fs._get_dir_entry(p)
            head=entry.get_cluster()
            chain=tuple(fs.fs.get_cluster_chain(head)) if head else ()
            assert len(chain)==(entry.filesize+511)//512 and p.casefold() not in paths
            paths[p.casefold()]=chain
        assert len(used)==count
        if step:
            assert len(paths)==step['app_count'] and [list(v) for v in runs(paths[TARGET])]==step['media']['runs']
    return paths,used


def inventory():
    root,js,proof,_=audit_start('enhanced',R13,'cycle2')
    initial,h=read_receipt(HOME/(R13+'-enhanced-cycle1'),'restore-cold','enhanced',R13)
    assert h==proof['receipt']
    second,pin=read_receipt(root,'install-applied','enhanced',R13)
    assert pin==APPLIED
    cold,menu=read_receipt(root,'install-cold','enhanced',R13)
    require_cold(root,cold)
    assert second=={k:v for k,v in cold.items() if k!='install-cold'}
    verify_origin(second,proof)
    js.extend((root/k/'writes.bin',second[k]['pin']) for k in ORDER[:2])
    steps=[initial['install-applied'],initial['restore-applied'],second['install-applied']]
    snapshots=[state(js[:1])]+[state(js[:n],r) for n,r in zip((3,6,9),steps,strict=True)]
    up=folder('enhanced',R13)
    meta=record('enhanced',R13)
    order=[p.casefold() for p,_ in app_files(*read(up/'USB/GD13MY',tuple(meta['archive'])))]
    _,folders,_,archives,changed=selection(True)
    undo=[p.casefold() for p,_ in app_files(*read(folders[1]/'USB/GD13MY',archives[1]))]
    assert len(order)==18 and len(undo)==12 and set(undo)==changed and set(order)==changed|OWNED
    assert [p for p in order if p not in OWNED]==undo
    assert [q['tail']['marker_cluster'] for q in steps]==[322420,1509,1509]
    for i,(paths,used) in enumerate(snapshots):
        assert len(paths)==(125 if i%2 else 119)
        if i:
            prev=snapshots[i-1][0]
            assert all(paths[p]==prev[p] for p in paths.keys()-set(order))
    return snapshots,order,undo,dict(first=h,applied=pin,cold=menu)


def exposure(media):
    if any(n<=0 for _,n in media) or sum(n for a,n in media)!=152767:raise ValueError('wrong RBMedia size')
    chain=[k for a,n in media for k in range(a,a+n)]
    if len(set(chain))!=len(chain) or min(chain)<2 or max(chain)>=END:
        raise ValueError('invalid layout')
    sectors=span(media,27222,152766)
    return dict(runs=media,tail_1501_contiguous=media[-1][1]>=1501,
                backwards=any(a>b for (_,a),(b,_) in zip(sectors,sectors[1:])),
                overlap_3083_3091=any(a<=3091 and b>=3083 for a,b in sectors))


def forecast(mat,order,undo):
    controls=[]
    for i,(members,marker) in enumerate(((order,322420),(undo,1509),(order,1509))):
        files,used=mat[i+1]
        high={k for k in used if k>=LIMIT}
        actual={p:runs(files[p]) for p in members}
        size=sizes(files,members)
        natural=trial(*basis(mat[i],members,marker,high,False),size,members)
        miss=[p for p in members if natural[p]!=actual[p]]
        if i:
            assert miss[0]==TARGET and not set(GAP)&used
            assert trial(*basis(mat[i],members,marker,high,True),size,members)==actual
        else:assert not miss
        controls.append(dict(marker=marker,observed_above_budget=runs(sorted(high)),
                             first_mismatch_without_gap=miss[0] if miss else None,
                             gap_assumed=bool(i),matched_files=len(members),media_runs=actual[TARGET]))
    high={k for k in mat[3][1] if k>=LIMIT}
    size=sizes(mat[0][0],undo)
    assert size==sizes(mat[2][0],undo)
    variants=[]
    for skip in (False,True):
        for extra in (set(),high,range(LIMIT,END)):
            basis_args=basis(mat[3],undo,1509,extra,skip)
            out=trial(*basis_args,size,undo)
            assert out and set(out)==set(undo)
            variants.append(dict(skip=skip,high_window=len(extra),manager=out[MANAGER],
                                 media=exposure(out[TARGET])))
    return controls,variants


def compare(marker,manager,media):
    """Report the prediction error without inferring speed or changing the release gate."""
    from pathlib import Path
    from check_a011_lineage import SECOND_COLD
    path=(Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration'
          /'oasis91/a011-r13-cycle2-cursor.json')
    raw=path.read_bytes().replace(b'\r\n',b'\n')
    if sha256(raw).hexdigest()!='aefc58c7b804512d0794e3e66e47e098863ec8e8d5d7450f5f9b3f4038f5108c':
        raise ValueError('different pre-restore prediction')
    plan=json.loads(raw)
    views=plan['predictions']
    if (plan['receipts']['cold']!=SECOND_COLD or len(views)!=6 or
            any((v['manager'],v['media'])!=(views[0]['manager'],views[0]['media']) for v in views)):
        raise ValueError('ambiguous prediction')
    observed=exposure([list(pair) for pair in media])
    return dict(marker_match=marker==plan['assumed_restore_marker'],
                manager_match=[list(pair) for pair in manager]==views[0]['manager'],
                media_match=observed==views[0]['media'],observed=observed)


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('offline control only')
    mat,order,undo,pins=inventory()
    controls,variants=forecast(mat,order,undo)
    return dict(version=R13,physical=False,modified=False,release=False,receipts=pins,
                model='next fit from assumed marker + 1; gap and previous upper sectors fitted, not physical limits',
                gap=[GAP.start,GAP.stop-1],controls=controls,assumed_restore_marker=1509,
                predictions=variants,observed_second_restore=False)


if __name__=='__main__':print(json.dumps(run(),indent=2))
