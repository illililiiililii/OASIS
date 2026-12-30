"""Guidance admission under serial backpressure, isolated ARM model only."""
import json
from pathlib import Path
from check96_drain import AudioPreemption, AHEAD, PAIR, DRAIN, trial, validate, FLAGS

BOTH = '-DOASIS_BOTH97'


def compare():
    if not __debug__:
        raise ValueError('require checks')
    prior = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91/drain96.json'
    cases = json.loads(prior.read_bytes())
    assert len(cases) == 36
    arm = AudioPreemption()
    arm.run_arm('ce_flow94.c', *FLAGS, AHEAD, PAIR, DRAIN, BOTH, '-DGUARDS94')
    rows = []
    for row in sorted(cases, key=lambda r:r['kind']!='REJECT94'):
        w,k,n = row['wake'],row['kind'],row['amount']
        assert k in ('HOLD95','REJECT94')
        options = (AHEAD,PAIR,DRAIN,'-DTRACE_BUSY96',f'-D{k}={n}')
        new = trial(arm,w,*options,BOTH)
        data = validate(new[:31], w, n if k=='HOLD95' else 0)
        print(w,k,n,*new[:3],new[31],new[-1],flush=True)
        assert len(new)==45 and new[32:44]==(0,)*12 and not data['driver_full']
        assert new[-1]<=new[31] and new[31]==row['resumed']
        if k=='REJECT94':
            old = trial(arm,w,*options)
            assert list(old[:15])==row['counts'] and old[31]==row['resumed']
            assert new[15:31]==old[15:31]
        if not new[-1]:
            assert list(new[:15])==row['counts']
        assert new[0]>=row['counts'][0]
        if (w,k,n)==(48,'REJECT94',4):
            assert new[:3]==(40,40,128) and new[-1]==1 and new[5]==0
        if (w,k,n)==(48,'REJECT94',99):
            assert new[31]==new[-1]==1 and new[5]==16384 and new[:3]==(13,5,17)
        rows.append(dict(wake=w,kind=k,amount=n,prior=row['counts'][:3],
                         counts=list(new[:15]),returned=new[31],second=new[-1]))
    return dict(physical=False,synthetic=True,complete=sum(r['counts'][0]==40 for r in rows),cases=rows)


if __name__=='__main__':
    print(json.dumps(compare()))
