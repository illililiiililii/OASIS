"""Reproduce serial backpressure while the last guidance packets drain."""
from check96_returned import AudioPreemption,AHEAD,PAIR,trial,validate,FLAGS
import json

DRAIN='-DOASIS_DRAIN96'


def compare():
    if not __debug__:
        raise ValueError('full checks required')
    arm=AudioPreemption()
    arm.run_arm('ce_flow94.c',*FLAGS,AHEAD,PAIR,DRAIN,'-DGUARDS94')
    rows=[]
    for wake,kind,amount in ([(4,'HOLD95',121)]+[(48,'REJECT94',i) for i in (4,3,99,1,2)]+
            [(w,'HOLD95',h) for w in (4,16,32,48,64) for h in (40,60,80,100,120,140)]):
        hold=amount if kind=='HOLD95' else 0
        flags=(AHEAD,PAIR,'-DTRACE_BUSY96',f'-D{kind}={amount}')
        before=trial(arm,wake,*flags)
        after=trial(arm,wake,*flags,DRAIN)
        a,b=(validate(raw[:31],wake,hold) for raw in (before,after))
        assert len(before)==len(after)==44 and before[:8]==after[:8] and before[9:32]==after[9:32]
        assert not b['driver_full'] and after[32:]==(0,)*12
        assert a['accepted']==(13 if kind=='REJECT94' and amount>=4 else 40)
        if not rows:
            assert before[32:]==(2724,2733,108,0,18,6,3840,2224,2160,0,0,0)
        print('drain',wake,kind,amount,before[8],after[8],*after[:3],flush=True)
        rows.append(dict(wake=wake,kind=kind,amount=amount,before_busy=a['driver_full'],
                         first_busy=list(before[32:]),counts=list(after[:15]),resumed=after[31]))
    return rows


if __name__=='__main__':
    print(json.dumps(compare(),allow_nan=False))
