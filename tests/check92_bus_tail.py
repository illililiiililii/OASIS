"""Compare the observed last mixer calls and the failing lane's nominal deadline."""
import json
from math import ceil

from check92_report import ROOT,read
from check92_tail import examine
from check92_uy import reference
from check92_schedule import one

SUFFIX='DrainPairRowsCombinedSourcesFast'
HZ=32768


def report():
    ref=reference()
    old,new=(examine(SUFFIX+suffix,ref) for suffix in ('1','Bus1'))
    for run in (old,new):
        assert run['video_tx']=={'36':30,'37':10,'45':17} and not run['gain_restarts']
        assert run['landmarks']['driver']==210 and run['identical_video']==42
    assert not old['chain_passed'] and old['missing']==[0,35,69]
    assert old['frames_in_unread_signal_calls']==288 and old['duration_ms']==6.531
    assert new['chain_passed'] and not new['unread'] and new['missing']==[0,35]
    assert new['matched_calls']==177 and new['landmarks']['bus']==204
    before,after=(read(ROOT/r['tag']/'closed89.json') for r in (old,new))
    assert 'drain_periods92' not in before and after['drain_periods92']==4
    selected=[before['preferred92'],after['preferred92']]
    # Different availability. Preserve the failed schedule comparison.
    assert selected==[2,3]
    assert before['source92']==after['source92']
    # No edits to the old trace. Model only the next boundary using its
    # nominal DMA start, not a hypothetical emulated output or sample.
    half,opposite=before['bus']['events'][-2:]
    assert half[4:6]==[2080,2080] and opposite[4:6]==[0,2080]
    edges=before['saf']['edges']
    assert edges[-4][3]-min(e[3] for e in edges)==8320
    assert half[0]<old['unread'][0]['end']<=old['last_mix']<opposite[0]
    period=ceil(4160*HZ/44100)
    assert opposite[1]-half[1]==period//2
    due=half[1]+period
    prior=old['ticks']
    assert prior['reset']<opposite[0]<before['end']<due
    floor=prior['goodbye_reply']+int(189*HZ/1000)
    assert due<floor
    # This time require the actual read of the final half before reset.
    pair=after['bus']['events'][-3:-1]
    assert [e[4] for e in pair]==[0,2080]
    assert new['last_mix']<pair[0][0]<pair[1][0]==new['final_slot']<new['ticks']['reset']
    assert len(after['saf']['edges'])==2*new['matched_calls']
    clock=one('CombinedSourcesFastBus1')
    assert clock['service_discovery']
    return dict(old_tag=old['tag'],new_tag=new['tag'],clock=clock,
                tick_hz=HZ,preferred_cpus=selected,same_schedule=(selected[0]==selected[1]),
                prior_trace=dict(nominal_boundary=due,observed_end=before['end'],
                    four_period_estimate=floor,estimated_margin_ticks=floor-due,
                    observed_read=False),
                new_trace=dict(last_read=new['final_slot'],matched=new['matched_calls'],
                    reset=new['ticks']['reset'],reset_margin_ticks=new['ticks']['reset']-new['final_slot'],
                    missing_samples=new['frames_in_unread_signal_calls']))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    print(json.dumps(report(),indent=2,allow_nan=False))
