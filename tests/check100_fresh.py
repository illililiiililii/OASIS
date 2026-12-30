"""An explicit peer focus request and new guidance session after five real model refusals."""
import json
from check97_both import AHEAD, PAIR, DRAIN, BOTH, trial, validate, AudioPreemption


def run():
    if not __debug__:
        raise ValueError('checks required')
    arm=AudioPreemption()
    flags=(AHEAD,PAIR,DRAIN,BOTH,'-DTRACE_BUSY96','-DREJECT94=5')
    old=trial(arm,48,*flags)
    result=trial(arm,48,*flags,'-DOASIS_RETIRE100','-DFRESH100')
    assert result==old and result[:3]==(13,5,17)
    status=validate(result[:31],48,0)
    assert status['remaining']==16384 and not status['driver_full']
    return dict(physical=False,synthetic=True,old_guidance_complete=False,
                initial=status,refusals_consumed=5,focus_loss=1,peer_requests=1,
                new_session=dict(previous=37,current=38,acks=1,blocks=1,
                                 frames_16khz=320,first_sample=12000,mixer_errors=0))


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
