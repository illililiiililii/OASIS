"""R13 paired installation and rollback order bounds in the two recorded cluster pools."""
import json
import sys
from check_a011_restore_window import HOME,read_receipt,read,app_files,selection,lab,SEED
from check_a011_restore_window import read_disk,verify_raw_chains,END,PyFatBytesIOFS,BytesIO,state
from check_a011_restored_sectors import R13_PIN
from check_a011_readback import record,R13
from check_a011_pair import folder
from itertools import permutations,product
from check_a011_restore_window import allocate,budget,runs,MANAGER,TARGET,OWNED
from check_a011_rear_seek import span


def ranges(blocks):
    return [(a,a+n) for a,n in runs(sorted(blocks))]


def simulate(order,pool,start,previous,sizes,limits=None):
    assert len(pool)==sum(sizes.values()) and len(set(order))==len(order)==len(sizes)
    returned={}
    held=set()
    for p in order:
        if p not in previous:continue
        owned=pool.intersection(previous[p])
        assert not held.intersection(owned)
        if p==MANAGER:assert not owned
        held.update(owned)
        returned[p]=ranges(owned)
    original=ranges(pool-held)
    def trial(sequence):
        free=original.copy()
        cursor=start
        layout={}
        for p in sequence:
            joined=[]
            for a,b in sorted(free+returned.get(p,[])):
                if joined and a==joined[-1][1]:joined[-1]=(joined[-1][0],b)
                else:
                    assert not joined or a>joined[-1][1]
                    joined.append((a,b))
            if sum(b-a for a,b in joined)<sizes[p]:return None
            free,cursor,layout[p]=allocate(joined,cursor,sizes[p])
            if limits and len(layout[p])>len(limits[p]):return None
        assert not free
        return layout
    return trial


def choices(order):
    assert order[:2]==['/application/bgnavi.bmp',MANAGER]
    groups={}
    for name in order[2:]:
        if name not in OWNED:groups.setdefault(name.split('/')[2],[]).append(name)
    assert list(groups)==['av','bt','navi']
    owned=[p for p in order if p in OWNED]
    for perm in permutations(groups):
        for parts in product(*(permutations(groups[g]) for g in perm)):
            yield order[:2]+[p for group in parts for p in group+(tuple(owned) if group[0].split('/')[2]=='navi' else ())]


def select(order,original,actual):
    prev={p:len(v) for p,v in original.items()}
    size={p:len(actual[p]) for p in order}
    baseline={p:runs(actual[p]) for p in order}
    margin=budget(prev,size)['margin']
    pool={k for p in order for k in actual[p]}
    trial=simulate(order,pool,actual[order[0]][0],original,size)
    assert trial(order)==baseline
    feasible=0
    retained=[]
    for i,seq in enumerate(choices(order)):
        assert set(seq)==set(order) and len(seq)==len(order)
        if budget(prev,{p:size[p] for p in seq})['margin']<margin:continue
        r=trial(seq)
        if r is None:continue
        feasible+=1
        if all(len(r[k])<=len(baseline[k]) for k in r):
            retained.append((seq,r))
    assert retained[0][0]==order and retained[0][1]==baseline
    return retained,dict(orders=i+1,feasible=feasible,retained=len(retained),margin=margin)



def cross(order,undo,stock,installed,after):
    up,summary=select(order,stock,installed)
    pool={k for p in undo for k in after[p]}
    prev={p:len(v) for p,v in installed.items() if p not in OWNED}
    size={p:len(after[p]) for p in undo}
    expected={p:runs(after[p]) for p in undo}
    margin=budget(prev,size)['margin']
    valid=[seq for seq in choices(undo) if budget(prev,{p:size[p] for p in seq})['margin']>=margin]
    assert valid[0]==undo
    matched=better=avoid=straight=0
    seen=set()
    for i,(sequence,layout) in enumerate(up):
        previous={p:tuple(k for a,n in layout[p] for k in range(a,a+n)) for p in undo}
        trial=simulate(undo,pool,after[undo[0]][0],previous,size,expected)
        if not i:assert trial(undo)==expected
        for seq in valid:
            r=trial(seq)
            if not r:continue
            if r[TARGET][-1][1]<1501:continue
            matched+=1
            media=r[TARGET]
            seen.add(tuple(media))
            better+=len(media)<len(expected[TARGET])
            path=span(media,27222,152766)
            if all(b<3083 or a>3091 for a,b in path):
                avoid+=1
            if all(a[1]<=b[0] for a,b in zip(path,path[1:])):straight+=1
    assert tuple(expected[TARGET]) in seen
    return dict(install=summary,install_layouts=len({tuple(q[TARGET]) for _,q in up}),
                restore_margin=margin,restore_orders_at_margin=len(valid),pairs=len(up)*len(valid),
                retained_pairs=matched,restored_layouts=len(seen),fewer_extents=better,
                avoiding_3083_3091=avoid,without_backwards_step=straight)


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed PC recordings only')
    root=HOME/(R13+'-enhanced-cycle1')
    report,pin=read_receipt(root,'restore-applied','enhanced',R13)
    assert pin==R13_PIN
    meta=record('enhanced',R13)
    order=[p.casefold() for p,_ in app_files(*read(folder('enhanced',R13)/'USB/GD13MY',tuple(meta['archive'])))]
    _,folders,_,archives,changed=selection(True)
    undo=[p.casefold() for p,_ in app_files(*read(folders[1]/'USB/GD13MY',archives[1]))]
    assert set(undo)==changed and set(order)==changed|OWNED
    with lab.hold(lab.STOCK,lab.MEDIA,[SEED]):
        disk=read_disk([SEED])
        assert verify_raw_chains(disk,END-2)==322418
        with PyFatBytesIOFS(BytesIO(disk)) as fs:
            stock={}
            for p in fs.walk.files('/'):
                head=fs._get_dir_entry(p).get_cluster()
                stock[p.casefold()]=tuple(fs.fs.get_cluster_chain(head)) if head else ()
    del disk
    _,installed=state(root,report,'install-cold')
    _,after=state(root,report,'restore-applied')
    assert len(stock)==len(after)==119 and len(installed)==125
    assert stock.keys()==after.keys()==installed.keys()-OWNED
    assert all(stock[p]==installed[p]==after[p] for p in stock.keys()-changed)
    assert all(len(stock[p])==len(after[p]) for p in stock)
    assert len(order)==18 and len(undo)==12 and [p for p in order if p not in OWNED]==undo
    result=cross(order,undo,stock,installed,after)
    assert result['install']['margin']==meta['stages']['install']['margin']
    assert result['restore_margin']==meta['stages']['conditional_restore']['margin']
    return dict(version=R13,physical=False,modified=False,receipt=pin,
                scope='fixed endpoint pools and cursors, no increase in file extents',
                result=result)


if __name__=='__main__':print(json.dumps(run(),indent=2))
