"""Require exact guide, video and touch parity on the integrated R12 sources."""
from functools import partial
import json
import sys

from check_a011_retry_timing import collect,reference,runner
from check_a011_pair import sizing12


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('R12 isolated ARM only')
    prior=reference('r10-retry-input')['session']
    matrix=tuple((x['after'],x['refusals']) for x in prior['cases'])
    assert len(set(matrix))==len(matrix)==21
    check=partial(collect,baseline=prior,matrix=matrix,exact=True)
    result=runner.verify(check,swipe=True,display_retry=True,retry_read=True,
                         wave_open=True,version_return=True)
    assert result['composition']==sizing12()['sources'] and result['identity']=='temporary laboratory'
    assert not any(result[k] for k in ('physical','installed','release'))
    assert len(result['usb_cases'])==26 and result['controls']==10
    report=result['session']
    assert report['frame_columns']==prior['frame_columns']
    assert report['input_hash']==prior['input_hash']
    rows=[x['summary'] for x in report['cases']]
    assert rows==prior['cases']
    assert all(r['touch_count']==32 and r['resources_released'] and
               r['blit_count']==r['video_ack'] and r['last_blit_gap_ms']==33 for r in rows)
    failures=[r for r in rows if not r['normal_playback_pass']]
    assert sorted((r['after'],r['refusals']) for r in failures)==[(1,99),(3,99)]
    assert all(not r['original_complete'] and r['lost_sessions']==6 and
               r['accepted_session']==18 and r['video_ack']==180 for r in failures)
    return dict(revision='A011-R12',physical=False,installed=False,speaker_verified=False,
                input_hash=report['input_hash'],clock=report['clock'],matched=len(rows),
                normal_pass=len(rows)-len(failures),video_ack=sum(r['video_ack'] for r in rows),
                max_gap_ms=max(r['max_ack_gap_ms'] for r in rows),failures=failures)


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
