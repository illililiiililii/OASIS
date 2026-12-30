"""Compare every existing synthetic audio pressure case with PC retirement enabled."""
from hashlib import sha256
import json
from pathlib import Path

from check97_both import AHEAD, PAIR, DRAIN, BOTH, trial, validate, AudioPreemption, FLAGS

DOC=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'
REFERENCE='c4a24f92b7bc10590ed8deeb9916f2b674e750844ed54b2fe79b737e5a85796c'


def run(*,prime125=False,reacquire182=False):
    b=(DOC/'both97.json').read_bytes().replace(b'\r\n',b'\n')
    if not __debug__ or sha256(b).hexdigest()!=REFERENCE:
        raise ValueError('require all baseline cases')
    cases=json.loads(b)['cases']
    assert len(cases)==len({(r['wake'],r['kind'],r['amount']) for r in cases})==36
    arm=AudioPreemption()
    flags=(AHEAD,PAIR,DRAIN,BOTH,'-DOASIS_RETIRE100')
    if prime125:
        flags+=('-DOASIS_REFILL120','-DOASIS_COMMIT123','-DOASIS_PRIME125')
    if reacquire182:
        if not prime125:
            raise ValueError('full closed guidance setup required')
        flags+=('-DOASIS_REACQUIRE182',)
    arm.run_arm('ce_flow94.c',*FLAGS,*flags,'-DGUARDS94')
    failures=[]
    for row in cases:
        w,k,n=row['wake'],row['kind'],row['amount']
        assert k in ('REJECT94','HOLD95')
        data=trial(arm,w,*flags,'-DTRACE_BUSY96',f'-D{k}={n}')
        checked=validate(data[:31],w,n if k=='HOLD95' else 0)
        assert len(data)==45 and data[32:44]==(0,)*12 and not checked['driver_full']
        assert list(data[:15])==row['counts'] and (data[31],data[44])==(row['returned'],row['second'])
        if checked['accepted']!=40:
            failures.append([w,k,n])
    assert failures==[[48,'REJECT94',99]]
    return dict(physical=False,synthetic=True,baseline=REFERENCE,checked=len(cases),
                complete=len(cases)-len(failures),incomplete=failures,
                changed_pcm_counts=0,occupied_submissions=0)


if __name__=='__main__':
    import sys
    if sys.argv[1:] not in ([],['prime125'],['prime125','reacquire182']):
        raise ValueError('closed ARM pressure suite only')
    active=bool(sys.argv[1:])
    result=run(prime125=active,reacquire182=len(sys.argv)==3)
    if len(sys.argv)==3:
        result['reacquire182']=True
    if active:
        result.update(prime125=True,headers=4,packet_bytes=2048)
    print(json.dumps(result,indent=2))
