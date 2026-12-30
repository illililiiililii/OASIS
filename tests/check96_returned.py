"""Differential PC-only ARM test. No phone, speakers or fixture timing changes."""
import json
from pathlib import Path

from check96_start import AudioPreemption,FLAGS,trial,validate

AHEAD='-DOASIS_AHEAD96'
PAIR='-DOASIS_RETURNED96'


def report():
    if not __debug__:
        raise ValueError('full checks required')
    arm=AudioPreemption()
    arm.run_arm('ce_flow94.c',*FLAGS,AHEAD,PAIR,'-DGUARDS94')
    data=[]
    for wake,refusals in [(48,i) for i in (3,4,99,2,1)]+[(w,3) for w in (64,40,32,16,4)]:
        flag=f'-DREJECT94={refusals}'
        prior=trial(arm,wake,AHEAD,flag)
        now=trial(arm,wake,AHEAD,PAIR,flag)
        assert len(now)==32 and prior[15:]==now[15:31]
        a,b=validate(prior,wake,0),validate(now[:31],wake,0)
        if wake==48:
            assert a['accepted']==(40 if refusals<3 else 13)
            assert b['accepted']==(40 if refusals<=3 else 13)
            assert now[-1]==int(refusals>=2)
        assert not a['driver_full'] and not b['driver_full']
        assert b['accepted']>=a['accepted']
        assert b['accepted'] in (13,40) and now[-1] in (0,1)
        data.append(dict(wake=wake,refusals=refusals,ahead=a,returned=b,events=now[-1]))
        print('reject',wake,refusals,*prior[:3],*now[:3],now[-1],flush=True)
    old=json.loads((Path(__file__).resolve().parents[1]/
        'docs/research/gd13my-hardware-acceleration/oasis91/ahead96.json').read_bytes())
    assert old['ahead'] and len(old['trials'])==30
    for r in old['trials']:
        wake,hold=r['wake_ms'],r['hold_ms']
        cur=trial(arm,wake,AHEAD,PAIR,f'-DHOLD95={hold}')
        assert cur[-1]==0 and validate(cur[:31],wake,hold)==r['first96']
        print('hold',wake,hold,*cur[:3],flush=True)
    return dict(synthetic=True,identical_holds=len(old['trials']),rejections=data)


if __name__=='__main__':
    print(json.dumps(report(),allow_nan=False))
