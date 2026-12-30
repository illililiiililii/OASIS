"""Separate production video routing from synthetic decoder and audio fault results."""
import json
from pathlib import Path
from check100_fresh import AHEAD, PAIR, DRAIN, BOTH, trial, AudioPreemption


def check():
    if not __debug__:
        raise ValueError('assertions required')
    doc = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'
    ref = json.loads((doc/'fresh100.json').read_bytes())
    assert ref['synthetic'] and not ref['old_guidance_complete'] and ref['new_session']['current']==38
    arm = AudioPreemption()
    flags = (AHEAD,PAIR,DRAIN,BOTH,'-DTRACE_BUSY96','-DREJECT94=5',
             '-DOASIS_RETIRE100','-DFRESH100')
    control = trial(arm,48,*flags)
    active = trial(arm,48,*flags,'-DVIDEO101')
    assert active==control and active[:3]==(13,5,17)
    return dict(physical=False,synthetic=True,decoder='stub',display=False,phone=False,
                audio_reference='fresh100.json',audio_counts=list(active[:3]),video_session=71,video_credits=4,
                checkpoints=['before','retired','reacquired','fresh_complete'],
                short_rejected=True,failed_credit_propagated=True)


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
