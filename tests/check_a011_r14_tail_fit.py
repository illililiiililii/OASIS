"""R14 PC: filter two-return seek predictions before accepting a lossless size change."""
from collections import Counter
import json
import sys
from check_a011_shrink import load,trial,compatible,control,start,screen,TARGET,PIN


def baseline_order(d,caps,saved):
    up=d['up']|{TARGET:d['up'][TARGET]-saved}
    prev=None
    tails=[]
    failures=[]
    for i in range(4):
        inputs=start(d,i,prev)
        if inputs is None:return None
        prev=trial(*inputs,d['down'] if i%2 else up,d['undo'] if i%2 else d['order'])
        if not prev:return None
        if i%2:tails.append(prev[TARGET][-1][1])
        failures.extend((i,p) for p,chain in prev.items() if not compatible(i,p,chain,caps[i]))
    return tails,failures


def test():
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed recorded data only')
    d=load()
    matched=control(d)
    caps=[{k:len(v) for k,v in m['observed'].items()} for m in d['models']]
    assert baseline_order(d,caps,0)[0]==[7104,31879]
    results={}
    errors=Counter()
    missing=0
    candidates=range(0,90000,50)
    for saving in candidates:
        out=baseline_order(d,caps,saving)
        if out is None:
            missing+=1
            continue
        tails,fails=out
        if min(tails)<152767-119217:continue
        results[saving]=dict(tails=tails,rejected=len(fails))
        errors.update(fails)
    sampled={}
    for saving in (20500,21500,22000,22500,23000):
        sampled[saving]=screen(d,152767-saving)
    return dict(physical=False,release=False,installed=False,control=d['version'],matched=matched,
                pools=PIN,range=[candidates.start,candidates.stop,candidates.step],
                incomplete=missing,meets_tail=len(results),retained=sum(not a['rejected'] for a in results.values()),
                examples=[(k,results[k]) for k in sorted(results)[:1]+sorted(results)[-1:]],
                conflicts=[(i,p,n) for (i,p),n in sorted(errors.items())],orders=sampled)


if __name__=='__main__':print(json.dumps(test(),indent=2))
