"""Compare the instrumented and uninstrumented PC50 runs without changing either gate."""
import json
from check93_events import ROOT,verify_shadow
from check92_panel_report import audit
from check92_thunk_report import panels


def report():
    if not __debug__:
        raise ValueError('verification required')
    shadow,events=verify_shadow('11')
    target=audit('12')
    sample=json.loads((ROOT/'panel12/events.json').read_bytes())
    assert sample['shadow'] is False and sample['shadow_source']==shadow['source']
    assert sample['checks']>sample['clean']>sample['timer_hits']>0
    # Only the side-by-side observer measured line mismatches.
    sample.pop('unannounced_changes')
    cases=[]
    for n in '7','8','11','12':
        data=audit(n)
        raw=json.loads((ROOT/('panel'+n)/'current92.json').read_bytes())
        assert raw['edition']=='bt-guide' and raw['button']=='current-av'
        assert raw['second']['source']==data['source']
        assert raw['before']==raw['after']==dict(band=129,frequency_khz=94500)
        proof=panels(data,target)
        row=proof['first']
        row['changed_vs_12']=[p['changed'] for p in proof['changes']]
        row['input_sum_ms']=round(sum(row['input_to_target_ms']),3)
        if n in ('7','8'):
            assert sum(row['changed_vs_12'])==2
            p,=[p for p in proof['changes'] if p['changed']]
            assert p['bounds']==(321,16,323,17) and p['name']=='radio'
        else:
            assert not any(row['changed_vs_12'])
        cases.append(row)
    return dict(edition='bt-guide',physical=False,reference=events,candidate=sample,runs=cases)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
