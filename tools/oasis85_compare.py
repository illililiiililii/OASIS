"""Compare matched, complete PC AAC STOP sequences. No audio payloads."""
import json
from pathlib import Path
from statistics import median


def read_run(path):
    lines=Path(path).read_text(encoding='utf-8-sig').splitlines()
    detached=bool(lines and lines[-1]=='detached')
    if detached:
        lines.pop()
    rows=[json.loads(line) for line in lines]
    if not rows:
        raise ValueError('empty run')
    return rows,detached


def validate(rows,interval):
    last=0
    total=0
    for i,r in enumerate(rows,1):
        total+=513+(i-1)%19
        if (r['session']!=i or r['matched']!=total or
                r['flush'] is not bool(interval and i%interval==0) or
                not last<r['seconds']<float('inf')):
            raise ValueError(f'inconsistent session {i}')
        if not 0<r['max_heap']<=r['max_commit']<=4194304:
            raise ValueError('guest allocation')
        for name in ('code','writable','regions','blocks'):
            v=r['host'][name]
            if type(v) is not int or v<=0:
                raise ValueError(name)
        last=r['seconds']


def compare(first,other,interval):
    a,da=read_run(first)
    b,db=read_run(other)
    if interval<1 or not db:
        raise ValueError('missing STOP control')
    validate(a,0)
    validate(b,interval)
    n=min(len(a),len(b))
    if n<interval*2:
        raise ValueError('too few common sessions')
    def counts(rows,detached):
        common=rows[:n]
        samples=[r['host']['code'] for r in common]
        return dict(completed=len(rows),detached=detached,seconds=common[-1]['seconds'],
                    code_first=samples[0],code_last=samples[-1],code_peak=max(samples),
                    private_peak=max(x['private'] for x in common),
                    mean_code_delta=(samples[-1]-samples[0])/(n-1),
                    tail_code=median(samples[-interval:]),matched=rows[-1]['matched'])
    return dict(common=n,matched=a[n-1]['matched'],interval=interval,
                baseline=counts(a,da),control=counts(b,db))


if __name__=='__main__':
    import sys
    print(json.dumps(compare(sys.argv[1],sys.argv[2],int(sys.argv[3])),indent=2))
