"""Do different install allocations permit a low-risk first rollback? No package writes."""
import json
import sys
from check_a011_cursor import (inventory,trial,basis,sizes,join,runs,allocate,ranges,
                               GAP,LIMIT,MANAGER,TARGET,OWNED,R13)
from check_a011_paired_order import choices,budget,span


def acceptable(layout):
    if layout[-1][1]<1501:return False
    path=span(layout,27222,152766)
    return (all(a[1]<=b[0] for a,b in zip(path,path[1:]))
            and all(b<3083 or a>3091 for a,b in path))


def eligible(files,size,order):
    have={p:len(v) for p,v in files.items() if p not in OWNED}
    assert len(have)==119
    floor=budget(have,size)['margin']
    allowed=[seq for seq in choices(order) if budget(have,{p:size[p] for p in seq})['margin']>=floor]
    assert allowed[0]==order
    return allowed,floor


def gaps(pool,blocked):
    """Subtract a disjoint set of installed extents from sorted free intervals."""
    base=join(pool)
    result=[]
    for start,stop in join(blocked):
        while base and base[0][1]<=start:
            result.append(base.pop(0))
        while base and base[0][0]<stop:
            a,b=base.pop(0)
            if a<start:result.append((a,start))
            if b>stop:
                base.insert(0,(stop,b))
                break
    return result+base


def return_inputs(pool,layout,undo):
    occupied={p:join((a,a+n) for a,n in layout[p]) for p in undo}
    blocked=[r for v in occupied.values() for r in v]
    free=gaps(pool,blocked)
    returned={}
    for p,intervals in occupied.items():
        if p==MANAGER:continue
        returned[p]=[(max(a,x),min(b,y)) for a,b in intervals for x,y in pool if a<y and x<b]
    return free,1510,returned


def search(mat,order,undo,*,capture=None):
    stock,installed,restored=[m[0] for m in mat[:3]]
    up=sizes(installed,order)
    down=sizes(restored,undo)
    baseline={p:runs(installed[p]) for p in order}
    control={p:runs(restored[p]) for p in undo}
    high={k for k in mat[2][1] if k>=LIMIT}
    fixed=mat[1][1].difference(*(installed[p] for p in order))
    assert 322421 in fixed and 1509 not in fixed
    pool=ranges((set(range(2,LIMIT))|high)-fixed-set(GAP)-{1509})
    original=basis(mat[0],order,322420,set(),False)
    assert trial(*original,up,order)==baseline
    assert trial(*return_inputs(pool,baseline,undo),down,undo)==control
    installs,first=eligible(stock,up,order)
    restores,second=eligible(installed,down,undo)
    assert (first,second)==(4250,4275)
    accepted=paired=changed=0
    seen=set()
    best=None
    for seq in installs:
        layout=trial(*original,up,seq)
        if not layout or any(len(layout[p])>len(baseline[p]) for p in order):continue
        if len(span(layout[TARGET],184,1684))!=1:continue
        accepted+=1
        initial,cursor,prior=return_inputs(pool,layout,undo)
        seen.add(tuple(initial))
        for alternate in restores:
            free=initial
            pos=cursor
            result={}
            for p in alternate:
                free=join(free+prior.get(p,[]))
                if sum(b-a for a,b in free)<down[p]:break
                free,pos,result[p]=allocate(free,pos,down[p])
                if len(result[p])>len(control[p]):break
                if p==TARGET and result[p][-1][1]<1501:break
            else:
                paired+=1
                if capture is not None:capture(tuple(tuple(pair) for pair in result[TARGET]))
                if not acceptable(result[TARGET]):continue
                changed+=1
                rank=(len(result[TARGET]),sum(map(len,result.values())),seq,alternate)
                if best is None or rank<best[0]:
                    best=(rank,dict(install=seq,restore=alternate,installed=layout[TARGET],restored=result[TARGET]))
    return dict(install_margin=first,restore_margin=second,install_at_margin=len(installs),
                install_retained=accepted,restore_at_margin=len(restores),distinct_initial_free=len(seen),
                considered=accepted*len(restores),retained=paired,without_prior_seek_signature=changed,
                example=best[1] if best else None)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed offline data only')
    mat,order,undo,pins=inventory()
    print(json.dumps(dict(version=R13,physical=False,modified=False,release=False,receipts=pins,
        scope='model only, fitted gap and high sectors, first install and first restore',
        result=search(mat,order,undo)),indent=2))
