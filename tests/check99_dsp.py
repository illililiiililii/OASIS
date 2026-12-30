"""C64x+ producer semantics, same decoded frame and lease revocation points."""
import json
from pathlib import Path

import check96_dsp
import check96_dsp_pitch
import check96_dsp_cancel
import check97_dsp_window


def run():
    if not __debug__:
        raise ValueError('checked producer required')
    doc = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'
    previous = json.loads((doc/'dsp96-cancel.json').read_bytes())
    window = json.loads((doc/'dsp97-window.json').read_bytes())
    for key,expected in previous.items():
        historical = window.pop(key)
        assert dict(historical,source=expected['source']) == expected
    previous['window'] = window
    checks = [check96_dsp,check96_dsp_pitch,check96_dsp_cancel,check97_dsp_window]
    assert list(previous) == ['packed','planes','retire','window']
    for key,module in zip(previous,checks,strict=True):
        value = json.loads(json.dumps(module.run()))
        previous[key]['source'] = value['source']
        assert value == previous[key], key
    base = previous['retire']
    now = check96_dsp_cancel.run(preemptible=True)
    assert now['source'] == base['source'] and now['frame'] == base['frame']
    assert now['invalid'] == base['invalid']+1 and now['matching_aliases'] == base['matching_aliases']
    rows = []
    paired = now['cases'][:len(base['cases'])-1]+now['cases'][-1:]
    for old,new in zip(base['cases'],paired,strict=True):
        assert dict(old,rows_written=new['rows_written']) == new
        if old['during_row'] is not None:
            row = old['during_row']
            assert row < new['rows_written'] <= min(old['rows_written'],row+2)
            rows.append([row,old['rows_written']-row,new['rows_written']-row])
    assert len(now['cases']) == len(base['cases'])+8
    assert sum(c['render_success'] for c in now['cases']) == 1
    assert rows[0] == [0,16,2]
    return dict(physical=False,reference='ARM GNU, C64x+ semantics',legacy=list(previous),
                source=now['source'],frame=now['frame'],cases=len(now['cases']),
                invalid=now['invalid'],matching_aliases=now['matching_aliases'],
                cancel_row_and_rows_including_trigger=rows,
                first_write_bytes=[rows[0][1]*1600,rows[0][2]*1600],
                full_frame_poll_groups=[30,240],cache_calls_per_clean_return=3)


if __name__ == '__main__':
    print(json.dumps(run(),indent=2))
