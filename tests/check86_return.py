"""Offline .061 return run. Preserve a negative first eight and a negative release."""
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from oasis75_camera import STOCK_PRIMARY, STOCK_KEY_PIXELS, acquisition
from oasis78_composite import classify, explain


def summary(folder):
    raw=(folder/'rear86.jsonl').read_bytes()
    return measure(raw)


def measure(raw):
    rows=[json.loads(line) for line in raw.splitlines()]
    if [r['event'] for r in rows]!=['capture74']+['camera75']*(len(rows)-3)+['clear','end']:
        raise ValueError('unexpected observation window')
    start,clear,end=rows[0],rows[-2],rows[-1]
    edges=rows[1:-2]
    if not 16<=len(edges)<=128 or len(edges)%2 or not end['returned']:
        raise ValueError('missing edges or return')
    if not start['ticks']<=edges[0]['ticks']<=edges[-1]['ticks']<=clear['ticks']<=end['ticks']:
        raise ValueError('unordered trial')
    result=dict(sha256=sha256(raw).hexdigest(),request=start['ticks'],
                first_dma=edges[0]['ticks'],last_edge=edges[-1]['ticks'],
                camera_labels=clear['numbers'],release=end['isp'],
                primary_counts=dict(Counter(r['primary565'] for r in edges)))
    for scope,subset in [('first8',edges[:16]),('observed',edges)]:
        try:
            result[scope]=acquisition([start,*subset,clear])[0]
        except ValueError as err:
            result[scope]='FAIL '+str(err)
    def state(r):
        kind=classify(r)
        if kind=='visible' and (r['primary565']!=STOCK_PRIMARY or
                               r['key']!=0xf818 or r['keys']!=STOCK_KEY_PIXELS):
            return 'number_without_full_foreground'
        return kind
    result['layers']=dict(Counter(state(r) for r in edges))
    result['changes']=[dict(seq=r['seq'],edge=r['edge'],keys=r['keys'],number=r['number'],
                             state=state(r),delta=r['ticks']-edges[0]['ticks'])
                       for i,r in enumerate(edges) if not i or r['primary565']!=edges[i-1]['primary565']]
    try:
        result['full']=explain(rows)
    except ValueError as err:
        result['full']='FAIL '+str(err)
    return result


if __name__=='__main__':
    import sys
    result={Path(x).name:summary(Path(x)) for x in sys.argv[1:]}
    if not result or len(result)!=len(sys.argv)-1:
        sys.exit('require distinct trials')
    print(json.dumps(result,indent=2))
    sys.exit(0 if all(isinstance(r[k],dict) for r in result.values()
                      for k in ('first8','observed','full')) else 1)
