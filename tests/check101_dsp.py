"""Isolated producer. Keep the earlier all-aligned and fallback contracts."""
from itertools import product
import json
from check100_dsp import trace, run, wide


def luma(source,*,flags):
    return wide(source,flags=(*flags,'-DOASIS_PACK101_LUMA'))


def compare():
    legacy = run()
    current = run(luma)
    assert legacy==current
    before = trace(True)
    after = trace(True,group_luma=True)
    changed = []
    for i,offsets in enumerate(product((0,4),repeat=4)):
        y,u,v,pitch = offsets
        if not (y|pitch) and (u|v):
            assert (before[i],after[i])==(600,400)
            changed.append(offsets)
        else:
            assert before[i]==after[i]
    assert len(changed)==3
    crops={}
    for crop in range(0,16,2):
        a,b = (before,after) if crop==0 else (trace(True,crop=crop),
                                              trace(True,group_luma=True,crop=crop))
        assert all(x==y or (x,y)==(600,400) for x,y in zip(a,b,strict=True))
        changed_count=sum(x!=y for x,y in zip(a,b,strict=True))
        assert changed_count==[3,0,4,0][crop%8//2]
        crops[crop]=changed_count
    return dict(physical=False,cropped_row_cases=128,improved_by_left=crops,compiler=legacy['compiler'],source=current['source'],
                order='y u v pitch modulo 8',improved=changed,
                requests_before=before,requests_after=after,
                bytes_per_pair=2400,full_frame_if_luma_only=[144000,96000],
                differential=legacy['legacy'],preemptible=current['preemptible'],
                retired_bytes_at_first_store=current['retired_bytes_at_first_store'])


if __name__=='__main__':
    print(json.dumps(compare(),indent=2))
