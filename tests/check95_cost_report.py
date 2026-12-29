"""Counter shares cover only completed translations, up to tb_link_page."""
from itertools import pairwise
from hashlib import sha256
import json
import sys

from check92_current import audit,panels,ROOT
from check92_panel import STEPS
from check95_cost import ENGINE,FIELDS,check


def delta(a,b):
    assert a['frequency']==b['frequency']>0
    selected=(*FIELDS[1:],'wall','thread')
    values={k:b[k]-a[k]for k in selected}
    assert all(n>=0 for n in values.values())
    wall=values.pop('wall')/1e9
    cpu=values.pop('thread')/1e9
    assert wall>0 and values['lookup']>=values['miss']
    stages={k:values.pop(k)/b['frequency'] for k in ('intermediate','backend','total')}
    overhead=stages['total']-stages['intermediate']-stages['backend']
    assert overhead>=-1e-8
    return dict(wall_s=round(wall,6),thread_s=round(cpu,6),**values,
                completed_wall_s=round(stages['total'],6),intermediate_s=round(stages['intermediate'],6),
                backend_s=round(stages['backend'],6),other_s=round(overhead,6),
                completed_pct=round(100*stages['total']/wall,4))


def report(number):
    if not __debug__ or not number.isdecimal() or int(number)<17:
        raise ValueError('fresh desktop metrics required')
    folder=ROOT/('panel'+number)
    raw=(folder/'cost95.json').read_bytes()
    meta=json.loads(raw)
    panel=audit(number)
    stored=json.loads((folder/'current92.json').read_bytes())
    assert stored['button']=='current-av' and stored['edition']=='bt-guide'
    assert stored['before']==stored['after']==dict(band=129,frequency_khz=94500)
    comparison=panels(audit('2'),panel)
    assert stored==json.loads(json.dumps({**stored,**comparison}))
    assert panel['source']==meta['source']
    assert meta['engine']==ENGINE and meta['dll']==sha256(check(ENGINE).read_bytes()).hexdigest()
    labels,states=zip(*meta['entries'],strict=True)
    assert labels==(*STEPS,'end')
    assert all(set(s)==set(FIELDS)|{'wall','thread'}for s in states)
    zero=dict.fromkeys(states[0],0)
    zero['frequency']=states[0]['frequency']
    phases=[dict(phase=k,**delta(a,b))for k,(a,b) in zip(('boot',*STEPS),pairwise([zero,*states]),strict=True)]
    overall=delta(zero,states[-1])
    for field in FIELDS[1:10]:
        assert sum(p[field]for p in phases)==overall[field]
    return dict(panel=number,engine=meta['dll'],raw=sha256(raw).hexdigest(),
                source=meta['source'],observed='WindowedRun.run_window',frequency=zero['frequency'],
                overall=overall,actions=delta(states[0],states[-1]),phases=phases,
                ready_s=panel['ready_s'],full_frame_comparison=comparison['changes'],
                exact=not any(d['changed']for d in comparison['changes']))


if __name__=='__main__':
    print(json.dumps(report(*sys.argv[1:]),indent=2,allow_nan=False))
