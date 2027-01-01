"""Can a single normal installer and rollback order improve both R14 returns? No writes."""
from collections import Counter
import json
import sys

from check_a011_shrink import load, control, eligible, tree, options, start, trial, TARGET, join, allocate
from check_a011_repeat_rear import suffix, DOC
from check_a011_rear_seek import span
from check_a011_pair import R14, folder, read, sizes, selection
from check_a011_readback import record


def rollback_orders(inputs, branches, sizes, caps):
    """Prune only on actual capacity and per-file extent limits, not on speed."""
    if inputs is None:
        return
    free, cursor, prior = inputs
    layout = {}
    def walk(todo, left, pos):
        if not todo:
            yield layout.copy()
            return
        for p, sub in todo.items():
            usable = join(left + prior.get(p, []))
            if sum(b-a for a,b in usable) < sizes[p]:
                continue
            remain, where, chain = allocate(usable, pos, sizes[p])
            if len(chain) > caps[p]:
                continue
            layout[p] = chain
            yield from walk(sub, remain, where)
            del layout[p]
    yield from walk(branches, free, cursor)


def second(d, caps, i, previous, order):
    inputs = start(d, i, previous)
    if inputs is None:
        return
    layout = trial(*inputs, d['down'] if i==3 else d['up'], order)
    if not layout or any(len(v)>caps[i][k] for k,v in layout.items()):
        return
    if i==2 and len(span(layout[TARGET],184,1684))!=1:
        return
    return layout


def audit():
    if not __debug__ or sys.argv[1:]:
        raise ValueError('fixed RAM-only comparison')
    d = load()
    assert control(d)==[18,12,18,12]
    meta = record('enhanced',R14)
    _,roots,_,archives,_ = selection(True)
    for root,pins,kind,order in ((folder('enhanced',R14),tuple(meta['archive']),'up','order'),
                                 (roots[1],archives[1],'down','undo')):
        lengths = sizes(read(root/'USB/GD13MY',pins))
        assert lengths==d[kind] and list(lengths)==d[order]
    for i in range(2):
        receipt = json.loads((DOC/f'a011-r14-c{i+1}-restore.json').read_bytes())
        assert receipt['version']==R14 and not receipt['physical']
        for j in (0,1):
            row = receipt['rows'][3*j+1]
            assert row['media']['runs']==[list(x) for x in d['models'][2*i+j]['observed'][TARGET]]
    caps = [{k:len(v) for k,v in m['observed'].items()} for m in d['models']]
    current = {p:range(c) for p,c in d['existing'].items()}
    forward, margin = eligible(current,d['up'],d['order'])
    reverse, reserve = eligible(current|{p:range(c) for p,c in d['up'].items()},d['down'],d['undo'])
    assert (margin,reserve)==(4250,4275)
    grouped = tree(reverse)
    counts = [0]*4
    histogram = Counter()
    for first in options(start(d,0,None),tree(forward),d['up'],caps[0],0):
        counts[0]+=1
        inputs=start(d,1,first)
        for back in rollback_orders(inputs,grouped,d['down'],caps[1]):
            counts[1]+=1
            again=second(d,caps,2,back,list(first))
            if not again:
                continue
            counts[2]+=1
            undo=second(d,caps,3,again,list(back))
            if not undo:
                continue
            counts[3]+=1
            histogram[tuple(len(suffix(case[TARGET],p)[1]) for case in (back,undo)
                            for p in (119217,131558))]+=1
    assert counts==[3072,9984,5760,5760] and sum(histogram.values())==counts[-1]
    return dict(version=R14, physical=False, release=False, installed=False, model=d['version'],
                modeled_not_timed=True, eligible=[len(forward),len(reverse)], retained=counts,
                offsets=[119217,131558], repeated_orders=[dict(cycle1=k[:2],cycle2=k[2:],count=n)
                                                            for k,n in sorted(histogram.items())])


if __name__=='__main__':
    print(json.dumps(audit(),indent=2))
