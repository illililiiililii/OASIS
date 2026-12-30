"""Check local PC50 counters and the seven full screen comparisons."""
from collections import Counter
import json
from pathlib import Path

from check96_native import MAP,SELF
from check92_engine import PINS


def report():
    folder=Path(__file__).resolve().parents[2]/'Workspace/astra92/panel26'
    def read(name):
        return json.loads((folder/(name+'.json')).read_bytes())
    snap=read('native96')
    window=read('current92')
    mmu=read('tlb95')
    if not __debug__:
        raise ValueError('full validation required')
    assert (snap['sampler'],snap['map_hash'])==(SELF,MAP)
    assert mmu['dll']==PINS['store1'] and mmu['store_mode']==snap['mode']==0
    assert len(window['changes'])==7
    assert window['before']==window['after']==dict(band=129,frequency_khz=94500)
    assert (window['first']['number'],window['second']['number'])==(2,26)
    assert all(not r['changed'] and r['bounds'] is None for r in window['changes'])
    assert mmu['entries'][-1][0]=='end'
    counters=mmu['entries'][-1][1]
    assert counters['store_helper']==713303403 and counters['tag_notdirty']==704904046
    assert all(counters[k]==0 for k in ('hook_read','hook_write','hook_after','avoided'))
    all_pc=Counter(snap['all_pc'])
    active=Counter(snap['active'])
    count=snap['active_count']
    assert sum(all_pc.values())==snap['sample_count']==63506
    assert sum(active.values())==count==63503
    assert sum(snap['cycle_bits'].values())==snap['sample_count']-1
    delta=all_pc-active-Counter(snap['low'])
    assert sum(delta.values())==1 and all_pc==active+Counter(snap['low'])+delta
    def rank(group):
        return [dict(name=k,samples=n,pct=round(100*n/count,3)) for k,n in group.most_common(10)]
    native=Counter({k:n for k,n in active.items() if k.startswith('uc/')})
    return dict(top=rank(active),uc_top=rank(native),uc_pct=round(sum(native.values())*100/count,3),
                snapshot=snap,guest=counters,controls=window)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
