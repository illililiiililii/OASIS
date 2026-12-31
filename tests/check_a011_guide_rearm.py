"""A011 R10 private comparison. A later refused write can arm the next poll."""
import json
import sys
from unittest.mock import patch

import oasis_a011_receiver as driver
from check_a011_guide_retry import verify,verify_pressure,wrap
from check_a011_r10_pressure import Panel,trial,measure,reference
from check_a011_pair import verify_handoff,R10


def rearm(output,wave):
    original(output,wave)
    # Only the actual waveOutWrite result can rearm the next ordinary poll.
    # The extra pump does not call service_refused_guide recursively.
    current=output[driver.WAVE]
    assert driver.digest(current)==reference('r10-sizing')['sources'][driver.WAVE]
    if '--display' in sys.argv:
        driver.display_rearm(output)
        return
    old=b'if (refusal && result == WAVERR_STILLPLAYING && !*refusal)'
    new=b'if (refusal && result == WAVERR_STILLPLAYING)'
    assert current.count(old)==1
    output[driver.WAVE]=current.replace(old,new)


original=driver.guide_retry


def exercise(path,*args):
    verify_handoff((path.parent/'i30nav.dll').read_bytes(),R10)
    if '--wrap' in sys.argv:
        return wrap(path,*args,swipe=True)
    baseline=reference('r10-guide-matrix')['session']
    with patch.object(trial,'Moves',Panel):
        now=measure(path,*args,full=True)
    result=verify_pressure(baseline,now)
    if '--display' in sys.argv:
        recovered=set()
        for old,new in zip(baseline['cases'],now['cases'],strict=True):
            assert new['max_blit_gap_ms']<=old['max_blit_gap_ms']
            assert new['max_ack_gap_ms']<=old['max_ack_gap_ms']
            assert new['blit_count']==new['video_ack'] and new['last_blit_gap_ms']==33
            assert new['resources_released'] and new['touch_count']==32
            assert new['original_complete']==new['normal_playback_pass']==(new['refusals']!=99)
            if new['refusals']==99:
                assert new['lost_sessions']==6 and new['resets']==7
                assert new['accepted_session']==18 and new['video_ack']==180
            elif not old['original_complete']:
                recovered.add((new['after'],new['refusals']))
                assert new['max_blit_gap_ms']==223 and new['p95_blit_age_ms']==144
        assert recovered=={(1,7)}|{(p,n) for p in (1,3) for n in (8,9,10)}
    return result


def compare():
    if not __debug__ or sys.argv[1:] not in ([],['--wrap'],['--display'],['--display','--wrap']):
        raise ValueError('closed ARM trial only')
    with patch.object(driver,'guide_retry',rearm):
        result=verify(exercise,swipe=True)
    previous=reference('r10-sizing')['sources']
    assert previous.keys()==result['composition'].keys()
    assert {k for k,v in previous.items() if result['composition'][k]!=v}=={driver.UNIT if '--display' in sys.argv else driver.WAVE}
    assert not any(result[k] for k in ('installed','release','physical'))
    return result


if __name__=='__main__':
    print(json.dumps(compare(),indent=2,allow_nan=False))
