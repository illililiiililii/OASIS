"""Compare full and revoked C64x+ producer windows in the isolated ARM fixture."""
import json
from unittest.mock import patch
from check138_dsp import window
import check96_dsp_cancel as fixture
import check97_dsp_window as cropped


def segment(source,*,flags):
    return window(source,flags=(*flags,'-DOASIS_PACK148_RETIRE'))


def run():
    if not __debug__:raise ValueError('checked execution required')
    with patch.object(fixture,'compile_probe',window):
        prev=fixture.run(preemptible=True)
    with patch.object(fixture,'compile_probe',segment):
        now=fixture.run(preemptible=True,segment=True)
    cases=now.pop('cases')
    before=prev.pop('cases')
    assert prev==now and len(before)==23 and len(cases)==95
    original=[r for r in cases if r['column']==0]
    for old,new in zip(before,original,strict=True):
        for k in ('during_row','during_cache','cache_error','cache_calls','render_success'):
            assert old[k]==new[k]
        size=old['rows_written']*1600
        assert new['completed_bytes']==size-(2560 if old['during_row'] is not None else 0)
    assert sum(c['render_success'] for c in cases)==1
    assert cases[-1]['cache_error']==2 and cases[-1]['cache_calls']==2
    for c in cases:
        if c['during_row'] is not None:
            assert not c['render_success']
            assert c['completed_bytes']==3200*(c['during_row']//2)+640*(1+c['column']//160)
    with patch.object(cropped,'compile_probe',window):
        old_views=cropped.run()
    with patch.object(cropped,'compile_probe',segment):
        new_views=cropped.run(segment=True)
    assert old_views.pop('cancelled_after_rows')==16
    assert new_views.pop('cancelled_bytes')==640
    assert old_views==new_views and new_views['source']==now['source']
    assert not now['physical']
    return dict(**now,cropped=new_views,hardware_timing=False,compiler='GNU ARM reference',
                tests=len(cases),compared=len(original),extra_columns=sorted({c['column'] for c in cases}),
                max_bytes_per_group=[3200,640],first_store_bytes=[3200,cases[0]['completed_bytes']],
                groups_per_frame=[240,1200],clean_cache_calls=3,cache_fault_quarantined=True)


if __name__=='__main__':print(json.dumps(run(),indent=2))
