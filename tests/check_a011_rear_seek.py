"""Measure the FAT walk between stock image reads. Never modify a sector or preload artwork."""
from hashlib import sha256
import json
import sys
from check_a011_wait import ROOT,DOC,lab,inspect
from check_a011_restore_order import (HOME, R12, R12_PIN, TARGET, BLOCKS, read_receipt,
                                      state, selection, read, app_files, replay, runs)

CASES=('rear96Matched96Stock26','a011-r1-undo-camera','a011-r12-undo-camera',
       'rear96Matched97A010UndoLinear26')


def span(layout,first,end):
    """Logical offsets are inclusive. Coalesce sectors only within a contiguous interval."""
    result=[]
    pos=0
    for cluster,count in layout:
        if count<=0 or cluster<2:raise ValueError('invalid chain')
        lo=max(pos,first)
        hi=min(pos+count-1,end)
        if lo<=hi:
            result.append(((cluster+lo-pos)//128,(cluster+hi-pos)//128))
        pos+=count
    if not 0<=first<=end<pos:raise ValueError('interval outside file')
    return result


def observe(name):
    raw=(DOC/(name+'.json')).read_bytes()
    saved=json.loads(raw)
    row=saved.get('observation',saved)
    audit=inspect(row)
    key=row['key']
    art=row['record674']
    assert row['files']==119 and (art['first'],art['last'])==(151266,152766)
    assert (row['full']['warning'],row['full']['guide'])==(8005,15218)
    root=ROOT/('rear96'+key)/('compare89sync'+key)
    trace=(root/'mmc89.json').read_bytes()
    assert sha256(trace).hexdigest()==audit['mmc']
    t=row['inputs'][2][2]
    fat=lab.DISK_START_LBA+2048+3072
    data=fat+9216
    media={c+data-2:i for i,c in enumerate(c for a,n in row['runs'] for c in range(a,a+n))}
    assert len(media)==BLOCKS
    history=set()
    later=[]
    last=None
    for tick,lba,n,_,_ in json.loads(trace):
        elapsed=tick-t
        if elapsed>=audit['before']:continue
        for sector in range(lba,lba+n):
            if fat<=sector<data:
                if elapsed<0:history.add(sector-fat)
                else:later.append((elapsed,sector-fat))
            elif elapsed>=0 and sector in media:
                last=(elapsed,media[sector])
    assert last and last[1]==27222 and (not later or last[0]<later[0][0])
    path=span(row['runs'],last[1],art['last'])
    candidates=[k for a,b in path for k in range(a,b+1)]
    seen=[k for _,k in later]
    assert len(seen)==len(set(seen)) and set(seen)<=set(candidates)
    requested=set(seen)
    assert [k for k in candidates if k in requested]==seen
    fresh=[k for k in seen if k not in history]
    assert seen[:len(fresh)]==fresh
    assert len(seen)-len(fresh)==audit['reread_since_boot']
    first_old=next((tick for tick,k in later if k in history),None)
    gap=audit['before']-last[0]
    return dict(key=key,mmc=audit['mmc'],first8=audit['first8'],last_media=last,
                first_touch=runs(fresh),prior_touch=runs(seen[len(fresh):]),
                pre_art_gap=gap,first_fat=later[0][0] if later else None,
                first_prior_touch=first_old,art=audit['before'],full=audit['full']),row


def screen():
    root=HOME/(R12+'-enhanced-cycle1')
    report,pin=read_receipt(root,'restore-applied','enhanced',R12)
    assert pin==R12_PIN
    _,old=state(root,report,'install-cold')
    _,new=state(root,report,'restore-applied')
    _,folders,_,archives,changed=selection(True)
    order=[p.casefold() for p,_ in app_files(*read(folders[1]/'USB/GD13MY',archives[1]))]
    assert set(order)==changed and len(order)==12
    choices=replay(order,old,new,within=True)
    initial=choices[0]
    viable=[r for r in choices if 'short_at' not in r and r['budget']['margin']>=0
            and r['tail'][1]>=1501]
    retained=[r for r in viable if r['budget']['margin']>=initial['budget']['margin']
              and all(r['runs'][p]<=initial['runs'][p] for p in order)]
    def count(rows):
        paths=[span(r['media_layout'],27222,152766) for r in rows]
        return dict(orders=len(rows),without_backwards_step=sum(
            all(a[1]<=b[0] for a,b in zip(path,path[1:])) for path in paths),
            avoiding_3083_3091=sum(all(end<3083 or start>3091 for start,end in path)
                                   for path in paths))
    return dict(feasible=count(viable),preserve_extents_and_margin=count(retained))


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('pinned PC recordings only')
    observations=[observe(name) for name in CASES]
    assert len({row['record674']['sha256'] for _,row in observations})==1
    stock,old,undo,linear=[r for r,_ in observations]
    assert not any(r['first_touch'] or r['prior_touch'] for r in (stock,linear))
    for r in (old,undo):
        assert r['first_touch']==[(3083,9)] and sum(n for _,n in r['prior_touch'])==80
        assert r['first_fat']<r['first_prior_touch']<r['art']
    return dict(physical=False,modified=False,release=False,hz=32768,
                recordings=[r for r,_ in observations],fixed_pool=screen(),
                extra_gap=undo['pre_art_gap']-stock['pre_art_gap'],
                extra_full=undo['full']-stock['full'])


if __name__=='__main__':print(json.dumps(run(),indent=2))
