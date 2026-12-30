"""Validate the same seven display states, guest clock and per-stage address counters."""
from hashlib import sha256
from itertools import pairwise
import json
import sys

from check92_current import ROOT,audit,panels
from check92_panel import STEPS
from check95_tlb import ENGINE,FIELDS,check


def change(first,last,fields):
    diff={k:last[k]-first[k] for k in (*fields,'thread','wall')}
    assert all(isinstance(n,int) and n>=0 for n in diff.values())
    assert diff['wall']>0 and diff['victim_search']>=diff['victim_found']
    assert diff['flush_contexts']>=max(diff['floor_requests'],diff['resize_requests'])
    assert diff['entries_cleared']>=64*diff['flush_contexts']
    diff['thread_s']=round(diff.pop('thread')/1e9,6)
    diff['wall_s']=round(diff.pop('wall')/1e9,6)
    return diff


def verify(number,*,region_mode=None,store_mode=None,page_mode=None):
    fields=FIELDS
    engine=ENGINE
    if region_mode is not None:
        if region_mode not in (0,1,2):
            raise ValueError('invalid region mode')
        from engine95_region import FIELDS as extra
        fields=(*FIELDS,*extra)
        engine='region1'
    if store_mode is not None:
        if store_mode not in (0,1) or region_mode is not None:
            raise ValueError('invalid store mode')
        from engine96_store import FIELDS as extra
        fields=(*FIELDS,*extra)
        engine='store1'
    if page_mode is not None:
        if page_mode not in (0,1,2) or region_mode is not None or store_mode is not None:
            raise ValueError('invalid page mode')
        from engine96_pages import FIELDS as extra
        fields=(*FIELDS,*extra)
        engine='pages1'
    if not __debug__ or not number.isdecimal() or int(number)<19:
        raise ValueError('only new offline panels')
    folder=ROOT/('panel'+number)
    raw=(folder/'tlb95.json').read_bytes()
    meta=json.loads(raw)
    data=audit(number)
    saved=json.loads((folder/'current92.json').read_bytes())
    assert saved['button']=='current-av' and saved['edition']=='bt-guide'
    assert saved['before']==saved['after']==dict(band=129,frequency_khz=94500)
    expected=panels(audit('2'),data)
    assert saved==json.loads(json.dumps({**saved,**expected}))
    assert data['source']==meta['source']
    assert meta['engine']==engine and meta['dll']==sha256(check(engine).read_bytes()).hexdigest()
    assert meta.get('region_mode')==region_mode
    assert meta.get('store_mode')==store_mode
    assert meta.get('page_mode')==page_mode
    labels,counts=zip(*meta['entries'],strict=True)
    assert labels==(*STEPS,'end')
    assert all(set(row)==set(fields)|{'wall','thread'} for row in counts)
    start=dict.fromkeys(counts[0],0)
    rows=[dict(stage=name,**change(a,b,fields))
          for name,(a,b) in zip(('boot',*STEPS),pairwise([start,*counts]),strict=True)]
    total=change(start,counts[-1],fields)
    actions=change(counts[0],counts[-1],fields)
    for key in fields:
        assert sum(r[key] for r in rows)==total[key]==rows[0][key]+actions[key]
    minimum=meta['minimum']
    assert minimum in (0,512,1024,2048) and bool(total['floor_requests'])==bool(minimum)
    assert total['entries_cleared']>=minimum*total['flush_contexts']
    assert total['fill']>0 and total['store_helper']>0 and total['load_helper']>0
    if region_mode is not None:
        assert minimum==0 and not total['different']
        assert bool(total['recent_ram'])==bool(region_mode) and total['queries']>=total['recent_ram']
    if store_mode is not None:
        assert minimum==0 and bool(total['avoided'])==bool(store_mode)
        for r in [*rows,total,actions]:
            assert r['exec_ram']==r['resident']+r['no_descriptor']+r['empty_descriptor']
            assert r['exec_ram']<=r['protected_ram']
            assert r['avoided']<=r['exec_ram']-r['resident']
            assert r['tag_notdirty']+r['tag_mmio']+r['tag_miss']<=r['store_helper']
            assert max(r[k] for k in ('hook_read','hook_write','hook_after'))<=r['store_helper']
    if page_mode is not None:
        assert minimum==0 and bool(total['requests'])==bool(page_mode)
        assert bool(total['avoided'])==(page_mode==2) and bool(total['checked'])==(page_mode==1)
        for r in [*rows,total,actions]:
            assert not r['different']
            assert r['requests']==r['fresh']+r['recent']+r['resident']
            assert r['checked']+r['avoided']==r['fresh']+r['recent']
            assert r['requests']<=r['store_helper']
    return data,dict(panel=number,engine=meta['dll'],minimum=minimum,raw=sha256(raw).hexdigest(),
                     observed='WindowedRun.run_window',source=meta['source'],overall=total,actions=actions,
                     stages=rows,vs_panel2=expected['changes'],ready_s=data['ready_s'])


def report(first,second):
    a,base=verify(first)
    b,trial=verify(second)
    assert base['minimum']==0 and trial['minimum']>0 and base['engine']==trial['engine']
    compare=panels(a,b)
    return dict(baseline=base,candidate=trial,**compare,
                exact=not any(row['changed'] for row in compare['changes']))


if __name__=='__main__':
    args=sys.argv[1:]
    result=verify(args[0])[1] if len(args)==1 else report(*args)
    print(json.dumps(result,indent=2,allow_nan=False))
