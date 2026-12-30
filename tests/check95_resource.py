"""Recheck mixed ARM PC video sessions and sample process resources after teardown."""
from itertools import pairwise
import json
from check92_pair import WORK


def report(*,pack96=False):
    if not __debug__:
        raise ValueError('verification required')
    name='pack96lifea' if pack96 else 'lifetime95a'
    assert not (WORK/(name+'.err')).stat().st_size
    first,*records=map(json.loads,(WORK/(name+'.out')).read_bytes().splitlines())
    assert len(records)==48 and all(y['elapsed']>x['elapsed'] for x,y in pairwise(records))
    for i,r in enumerate(records,1):
        assert i==r['index'] and ('closed' in r)==(not i%4)
        assert r['normal']==2 and r['aborted']==r['rejected']==1
        assert r['pictures']==85+i%12+(7*i)%42
    observations=[dict(index=r['index'],**r['closed'])for r in records if 'closed' in r]
    def limits(key):
        v=[r[key]for r in observations]
        return [min(v),max(v)]
    def summary(key):
        return sum(r[key]for r in records)
    return dict(physical=False,source='ARM PC codec DLL, 42 synthetic AUs, I420 and UYVY byte comparisons',
                sessions=4*len(records),warmup_cycles_excluded=1,samples_after_gc=len(observations),
                normal=summary('normal'),rejected=summary('rejected'),aborted=summary('aborted'),
                frames=summary('pictures'),wall_s=records[-1]['elapsed'],initial=first['initial'],
                ranges={key:limits(key)for key in first['initial']},observations=observations)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
