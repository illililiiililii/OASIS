"""Read-only .061 rollback placement bounds from two verified enhanced menu cycles."""
from io import BytesIO
import json
import sys

from check_a011_lineage import read_receipt,ORDER,SEED,lab
from check_a011_restored_sectors import PINS,R12_PIN,PyFatBytesIOFS
from check_a011_pair import HOME,R6,R12,selection,read,app_files,OWNED,TARGET,budget
from check89_tail import MANAGER
from check89_layout import runs,END,BLOCKS
from gates46_resume import read_disk
from oasis29_interlock import LIMIT
from audit_gd13my_oem_app import verify_raw_chains


def bounds(spaces,need):
    """Best case independent of the guest allocator. No compaction or relocation."""
    if need<=0:raise ValueError('positive allocation required')
    last=1
    for first,count in spaces:
        if first<=last or count<=0 or first+count>END:raise ValueError('invalid free interval')
        last=first+count
    sizes=sorted((n for _,n in spaces),reverse=True)
    left=need
    for k,n in enumerate(sizes,1):
        left-=n
        if left<=0:
            return dict(available=sum(sizes),longest=sizes[0],minimum_runs=k,
                        single_start_count=sum(max(0,x-need+1) for x in sizes))
    raise ValueError('insufficient space')


def free_runs(occupied,limit):
    return runs(k for k in range(2,limit) if k not in occupied)


def state(root,receipt,phase):
    js=[SEED]+[(root/key/'writes.bin',receipt[key]['pin']) for key in ORDER[:ORDER.index(phase)+1]]
    assert all(p.resolve(strict=True)==p for p,_ in js)
    with lab.hold(lab.STOCK,lab.MEDIA,js):
        disk=read_disk(js)
    assert len(disk)==524288*512 and disk[13]==1
    assert verify_raw_chains(disk,END-2)==receipt[phase]['raw']['owned']
    with PyFatBytesIOFS(BytesIO(disk)) as fs:
        used={k for k in range(2,END) if fs.fs.fat[k]}
        files={}
        for p in fs.walk.files('/'):
            entry=fs._get_dir_entry(p)
            head=entry.get_cluster()
            blocks=tuple(fs.fs.get_cluster_chain(head)) if head else ()
            assert len(blocks)==(entry.filesize+511)//512 and p.casefold() not in files
            files[p.casefold()]=blocks
    assert len(used)==receipt[phase]['raw']['owned']
    assert [list(v) for v in runs(files[TARGET])]==receipt[phase]['media']['runs']
    return used,files


def allocate(free,cursor,size):
    """Next fit on sorted exclusive intervals, with at most one wrap."""
    if size<=0 or cursor<2 or cursor>END:raise ValueError('invalid geometry')
    previous=1
    for a,b in free:
        if not previous<a<b<=END:raise ValueError('expected disjoint coalesced intervals')
        previous=b
    left=size
    kept=[]
    taken=[]
    for low,high in ((cursor,END),(2,cursor)):
        for a,b in free:
            start=max(low,a)
            end=min(high,b)
            if start>=end:continue
            n=min(left,end-start)
            if n:
                taken.append((start,n))
                left-=n
            if start+n<end:kept.append((start+n,end))
    if left:raise ValueError('cannot reallocate this file')
    start,length=taken[-1]
    return sorted(kept),start+length,taken


def replay(order,old,new,*,within=False):
    """Counterfactual using only the exact final file-cluster pool, not a CE predictor."""
    from itertools import permutations
    fixed=order[:2]
    assert fixed==['/application/bgnavi.bmp',MANAGER]
    groups={}
    for p in order[2:]:
        group=p.split('/')[2]
        groups.setdefault(group,[]).append(p)
    assert list(groups)==['av','bt','navi']
    pool={c for p in order for c in new[p]}
    assert len(pool)==sum(len(new[p]) for p in order)
    available=pool.difference(*(old[p] for p in order))
    start=new[fixed[0]][0]
    original=[(a,a+n) for a,n in runs(sorted(available))]
    returns={p:[(a,a+n) for a,n in runs(sorted(pool.intersection(old[p])))] for p in order}
    assert not returns[MANAGER]
    result=[]
    def choices():
        from itertools import product
        for perm in permutations(groups):
            if within:
                for parts in product(*(permutations(groups[g]) for g in perm)):
                    yield perm,fixed+[k for part in parts for k in part]
            else:
                yield perm,fixed+[k for g in perm for k in groups[g]]
    for perm,sequence in choices():
        cursor=start
        free=original.copy()
        counts={}
        rb=None
        baseline=sequence==order
        assert sequence[:2]==fixed and len(sequence)==len(order) and set(sequence)==set(order)
        charge=budget({p:len(old[p]) for p in new},{p:len(new[p]) for p in sequence})
        for p in sequence:
            joined=[]
            for a,b in sorted(free+returns[p]):
                if joined and a==joined[-1][1]:joined[-1]=(joined[-1][0],b)
                else:
                    assert not joined or a>joined[-1][1]
                    joined.append((a,b))
            deficit=len(new[p])-sum(b-a for a,b in joined)
            if deficit>0:
                assert not baseline
                result.append(dict(order=list(perm),baseline=False,short_at=p,short_by=deficit,budget=charge))
                break
            free,cursor,layout=allocate(joined,cursor,len(new[p]))
            counts[p]=len(layout)
            if baseline:assert layout==runs(new[p]),(p,layout,runs(new[p]))
            if p==TARGET:rb=layout
        else:
            assert not free and rb and sum(n for _,n in rb)==BLOCKS
            result.append(dict(order=list(perm),media=len(rb),total=sum(counts.values()),
                               tail=rb[-1],baseline=baseline,budget=charge,
                               map_runs=counts['/application/navi/nfdnavigui_lit.gcf'],
                               bt_runs=counts['/application/bt/dhabiggui_lit.gcf']))
            if within:
                result[-1].update(sequence=sequence,runs=counts,media_layout=rb)
    assert len(result)==(6912 if within else 6) and result[0]['baseline']
    return result


def inspect(version,pin):
    root=HOME/(version+'-enhanced-cycle1')
    assert root.resolve(strict=True)==root
    receipt,digest=read_receipt(root,'restore-applied','enhanced',version)
    assert digest==pin and receipt['restore-applied']['app_count']==119
    assert not receipt['install-cold']['overlay_sectors'][0]
    occupied,old=state(root,receipt,'install-cold')
    after,new=state(root,receipt,'restore-applied')
    assert len(old)==125 and len(new)==119 and old.keys()-OWNED==new.keys()
    _,folders,_,archives,changed=selection(True)
    undo=read(folders[1]/'USB/GD13MY',archives[1])
    order=[p.casefold() for p,_ in app_files(*undo)]
    assert set(order)==changed and len(order)==len(changed)==12
    assert all(old[p]==new[p] for p in new.keys()-changed)
    assert len(old[TARGET])==len(new[TARGET])==BLOCKS
    marker=receipt['restore-applied']['tail']['marker_cluster']
    assert marker not in occupied|after
    occupied.add(marker)
    for p in OWNED:
        assert occupied.issuperset(old[p])
        occupied.difference_update(old[p])
    free_all=occupied.copy()
    # An optimistic ceiling, not a suggested deletion sequence. Even pretend
    # all replaced files could disappear at once, except the running updater.
    for p in changed-{MANAGER}:
        free_all.difference_update(old[p])
    # Replay the real final chains in archive order, retaining the running
    # updater's original allocation until after install.a disappears.
    current=None
    for p in order:
        assert occupied.issuperset(old[p])
        if p!=MANAGER:occupied.difference_update(old[p])
        assert occupied.isdisjoint(new[p]),p
        if p==TARGET:current=occupied.copy()
        occupied.update(new[p])
    occupied.remove(marker)
    occupied.difference_update(old[MANAGER])
    assert occupied==after and free_all<=current
    layout={}
    for label,limit in [('conservative',LIMIT),('volume',END)]:
        available=free_runs(current,limit)
        ceiling=free_runs(free_all,limit)
        candidates=[(c,n) for c,n in ceiling if n>=BLOCKS]
        layout[label]=dict(limit=limit,current=bounds(available,BLOCKS),
                           optimistic=bounds(ceiling,BLOCKS),possible_windows=candidates)
    scenarios=replay(order,old,new)
    from check_a011_readback import record
    assert scenarios[0]['budget']==record('enhanced',version)['stages']['conditional_restore']
    return dict(version=version,receipt=digest,observed=len(runs(new[TARGET])),
                layout=layout,orders=scenarios,marker=marker,observed_above_budget=sum(c>=LIMIT for c in new[TARGET]))


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('verified offline receipts only')
    return dict(physical=False,modified=False,clusters=BLOCKS,
                comparisons=[inspect(R6,PINS[R6]),inspect(R12,R12_PIN)])


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
