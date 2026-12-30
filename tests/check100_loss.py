"""PC ARM guidance failure containment, with unchanged audio completion criteria."""
import json
from check97_both import AHEAD, PAIR, DRAIN, BOTH, trial, validate, AudioPreemption


def run():
    if not __debug__:
        raise ValueError('assertions required')
    arm=AudioPreemption()
    options=(AHEAD,PAIR,DRAIN,BOTH,'-DTRACE_BUSY96')
    report=[]
    for amount in (99,4,1):
        flags=(*options,f'-DREJECT94={amount}')
        before=trial(arm,48,*flags)
        validate(before[:31],48,0)
        faults=('', '-DFAIL_FOCUS100','-DFAIL_CLOSE100') if amount==99 else ('',)
        for fault in faults:
            more=(fault,) if fault else ()
            after=trial(arm,48,*flags,'-DOASIS_RETIRE100',*more)
            assert before==after
            assert after[:3]==((13,5,17) if amount==99 else (40,40,128))
            report.append(dict(amount=amount,fault=fault,initial=list(after[:3]),
                               guidance_complete=after[0]==40,isolated_loss=amount==99 and not fault))
    return dict(physical=False,synthetic=True,wake_ms=48,cases=report)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
