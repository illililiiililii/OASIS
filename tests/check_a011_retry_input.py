"""Compare the first successful touch read after a guide output retry."""
from functools import partial
import json
import sys

from check_a011_retry_timing import runner,collect,reference
import oasis_a011_receiver as driver


def run():
    base=reference('r10-guide-matrix')['session']
    previous=reference('r10-guide-display')['session']
    matrix=tuple((c['after'],c['refusals']) for c in base['cases'])
    check=partial(collect,baseline=previous,matrix=matrix,exact=False)
    result=runner.verify(check,swipe=True,display_retry=True,retry_read=True)
    return evidence(result)


def evidence(result):
    base=reference('r10-guide-matrix')['session']
    previous=reference('r10-guide-display')['session']
    rows=result['session']['cases']
    assert result['session']['input_hash']==base['input_hash']
    assert result['composition'][driver.UNIT]=='cec42b6b829d1500dc91daccef93a6b2fe96fda4818414ae5ab55d041af05448'
    assert not any(result[k] for k in ('physical','installed','release'))
    assert result['session']['clock']==base['clock']
    after=dict(base,cases=[c['summary'] for c in rows])
    runner.verify_pressure(base,after)
    for data,a,b in zip(rows,previous['cases'],after['cases'],strict=True):
        if (a['after'],a['refusals'])==(3,4):
            assert b['last_read_ms']==717 and b['p95_blit_age_ms']==143
            assert data['frames'][1]==[34,177,177,142] and data['accepted'][-1]==[56,1]
            assert {k for k in a if a[k]!=b[k]}=={'p95_ack_gap_ms','p95_blit_age_ms','last_read_ms','last_read_by_ack'}
        else:
            assert a==b
        assert b['resources_released'] and b['touch_count']==32
        print(a['after'],a['refusals'],{k:(a[k],b[k]) for k in a if a[k]!=b[k]},file=sys.stderr)
        assert a['original_complete']==b['original_complete']
        assert b['last_blit_gap_ms']==33 and b['blit_count']==b['video_ack']
    # Preserve the entire changed timeline and all case summaries. Other
    # timelines are reproducible from the pinned input in the isolated run.
    changed,=[r for r in rows if (r['summary']['after'],r['summary']['refusals'])==(3,4)]
    result['session']=dict(after,frame_columns=result['session']['frame_columns'],
                           delayed={k:v for k,v in changed.items() if k!='summary'})
    return result


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed ARM comparison required')
    print(json.dumps(run(),indent=2,allow_nan=False))
