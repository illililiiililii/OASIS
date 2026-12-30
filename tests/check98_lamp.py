"""No device interfaces. Replay only recorded ARM observations to a local mock."""
from hashlib import sha256
import json
from check96_acquisition import DOC
from test_ce_audio_preemption import AudioPreemption


def replay():
    if not __debug__:
        raise ValueError('verified observations only')
    raw=(DOC.parent/'oasis53/arm.json').read_bytes()
    rows=json.loads(raw)['system']['trace']
    samples=[r[2][1] for r in rows]
    assert samples==[0,0,1,1,0,0,0,0]
    assert [r[2][0] for r in rows]==[0,0,0,2,2,0,2,0]
    arg='-DAV_OBSERVED98={'+','.join(map(str,samples))+'}'
    AudioPreemption().run_arm('ce_lamp98.c',arg)
    return dict(physical=False,synthetic=True,source=sha256(raw).hexdigest(),
                observed=len(samples),lamp_changes=2,emitted_with_fallback=5,
                live_owner=False,real_age_limit_known=False)


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
