"""Assess in-folder order as well as six groups. Never move files or change a restore kit."""
import json
import sys
from check_a011_restore_window import (HOME, R12, R12_PIN, TARGET, BLOCKS, read_receipt,
                                       state, selection, read, app_files, replay, runs)


def shortlist(rows,initial):
    original=rows[0]
    assert original['baseline'] and sum(r['baseline'] for r in rows)==1
    assert original['runs']==initial
    viable=[r for r in rows if 'short_at' not in r and r['budget']['margin']>=0]
    better=[r for r in viable if r['media']<initial[TARGET] and r['tail'][1]>=1501]
    safe=[r for r in better if all(r['runs'][p]<=initial[p] for p in initial)
          and r['budget']['margin']>=original['budget']['margin']]
    unique={tuple(map(tuple,r['media_layout'])) for r in safe}
    def rank(r):
        return (r['media'],r['total'],-r['tail'][1],r['sequence'])
    return dict(orders=len(rows),feasible=len(viable),fewer_media_runs=len(better),
                no_other_chain_worse=len(safe),layouts=len(unique),
                best=min(safe,key=rank) if safe else None,
                best_any=min((r['media'] for r in viable),default=None))


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('pinned R12 only')
    root=HOME/(R12+'-enhanced-cycle1')
    report,pin=read_receipt(root,'restore-applied','enhanced',R12)
    assert pin==R12_PIN
    _,old=state(root,report,'install-cold')
    _,new=state(root,report,'restore-applied')
    _,folders,_,archives,changed=selection(True)
    order=[p.casefold() for p,_ in app_files(*read(folders[1]/'USB/GD13MY',archives[1]))]
    assert len(order)==len(changed)==12 and set(order)==changed
    assert len(new[TARGET])==len(old[TARGET])==BLOCKS
    initial={p:len(runs(new[p])) for p in order}
    choices=replay(order,old,new,within=True)
    return dict(physical=False,modified=False,version=R12,receipt=pin,
                scope='actual final cluster pool only',initial=initial,
                result=shortlist(choices,initial))


if __name__=='__main__':print(json.dumps(run(),indent=2))
