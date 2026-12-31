"""Measure a bounded first touch reply after an OEM timeout. Closed R12 ARM only."""
from functools import partial
from contextlib import nullcontext
import json
import sys
from unittest.mock import patch

import oasis_a011_receiver as driver
from check_a011_retry_timing import collect,reference,runner
from check_a011_pair import sizing12

CASES=((3,0),(3,1),(1,1),(3,4),(1,10))


def change(raw):
    if driver.digest(raw)!=sizing12()['sources'][driver.UNIT]:
        raise ValueError('only the R12 composition')
    anchor=b'if (video->guide_read && video->touch_timeouts) limited=1;'
    if raw.count(anchor)!=1:raise ValueError('ambiguous recovery read')
    # Drain the full reply (including both points) after one failed IPC.
    # No second synchronous read this poll. No change to the owner queue.
    return raw.replace(anchor,b'if (video->touch_timeouts) limited=1;')


def run():
    if not __debug__ or sys.argv[1:] not in ([],['--cooldown'],['--remaining']):raise ValueError('fixed R12 stress inputs')
    mode='cooldown' if sys.argv[1:] else 'bounded'
    baseline=reference('r10-retry-input')['session']
    assert reference('r12-guide-matrix')['matched']==len(baseline['cases'])==21
    matrix=CASES
    if sys.argv[1:]==['--remaining']:
        matrix=tuple((r['after'],r['refusals']) for r in baseline['cases']
                     if (r['after'],r['refusals']) not in CASES)
        assert len(set(matrix))==len(matrix)==16
    build=driver.observe_acquire
    def modify(raw):
        return change(build(raw))
    with patch.object(driver,'observe_acquire',modify) if mode=='bounded' else nullcontext():
        result=runner.verify(partial(collect,baseline=baseline,matrix=matrix,exact=False),
                             swipe=True,display_retry=True,retry_read=True,wave_open=True,version_return=True,
                             space_read=mode=='cooldown')
    assert not any(result[k] for k in ('physical','installed','release'))
    assert result['identity']=='temporary laboratory'
    unit=result['composition'][driver.UNIT]
    assert result['composition']==sizing12()['sources']|{driver.UNIT:unit}
    assert unit!=sizing12()['sources'][driver.UNIT]
    assert len(result['usb_cases'])==26 and result['controls']==10
    out=[]
    for case,row in zip(matrix,result['session']['cases'],strict=True):
        current=row['summary']
        old,=[r for r in baseline['cases'] if (r['after'],r['refusals'])==case]
        assert current['normal_playback_pass']==old['normal_playback_pass']==(case[1]!=99)
        for key in ('sha256','last_blit_age_ms','accepted_bytes','lost_sessions','accepted_session',
                    'touch_count','resets','reads','picture_order'):
            assert current[key]==old[key],(case,key,current[key],old[key])
        out.append(dict(case=case,changes={k:[v,current[k]] for k,v in old.items() if current[k]!=v},
                        frames=row['frames'][:7],reads=row['reads']))
    return dict(physical=False,installed=False,release=False,unit=unit,cases=out)


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
