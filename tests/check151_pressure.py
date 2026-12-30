"""Re-run the separate deep guidance fault cases after changing ACK timing."""
import json
from check140_depth import run,one,AudioPreemption,DOC


def compare():
    if not __debug__:raise ValueError('full pressure checks required')
    baseline=json.loads((DOC/'depth140.json').read_bytes())['slots']['10']
    trial=run(10,boundary=True)
    # Keep failures visible even when a later independent session succeeds.
    failures=[r for r in trial['cases'] if not r['full']]
    recovered=one(AudioPreemption(),10,48,'REJECT94',5,video=True,boundary=True)
    assert len(trial['cases'])==36 and all(r['counts'][7:9]==[0,0] for r in trial['cases'])
    return dict(physical=False,synthetic=True,boundary=True,slots=10,complete=trial['complete'],
                incomplete=failures,prior_complete=baseline['complete'],
                identical_failure=failures==[baseline['failed']],
                five_rejections=recovered,independent_new_prompt=True,video_acks=4,
                cases=[dict(wake=r['wake'],kind=r['kind'],amount=r['amount'],counts=r['counts'])
                       for r in trial['cases']])


if __name__=='__main__':
    print(json.dumps(compare(),indent=2))
