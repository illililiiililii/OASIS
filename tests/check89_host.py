"""Compare original/opt-in PC previews, with no timing or frame result overrides."""
from hashlib import sha256
import json
from check89_camera import ROOT, DOC

OUT = DOC/'oasis89'


def saved(path, data):
    if path.exists():
        assert path.read_bytes() == data
    else:
        with path.open('xb') as dst:
            dst.write(data)


def read(tag):
    stem='compare89'+tag
    wd=ROOT/stem
    meta=json.loads((wd/'input89.json').read_bytes())
    end=json.loads((wd/'completion89.json').read_bytes())
    report=json.loads((OUT/(stem+'.json')).read_bytes())
    assert report['completion']==end and end['navi_ready_at_R'] and report['returned']
    assert report['hash']==sha256((wd/'rear86.jsonl').read_bytes()).hexdigest()
    assert meta['at']==26_000_000 and not meta['physical']
    for name,digest in end['screenshots'].items():
        assert sha256((wd/(name+'.png')).read_bytes()).hexdigest()==digest
    return wd,meta,end,report


def host(tag, trace):
    wd,meta,end,report=read(tag)
    raw=(wd/'cost89.json').read_bytes()
    events=json.loads(raw)
    assert [r['name'] for r in events]==['rear','clear','end','shutdown']
    last=events[-1]
    assert meta['trace']==trace and last['ticks']==end['end']
    assert last['irq']['24']==report['bus']['store_irq_pairs']
    assert last['wall_ns']>=end['wall_ns']>0
    by_call={k:round(n/c,2) for k,(c,n) in last['calls_ns'].items() if c}
    summary=dict(wall_s=end['wall_ns']/1e9,cpu_s=end['cpu_ns']/1e9,end_ticks=end['end'],
                 guest_seconds_per_wall_second=end['end']/32768*1e9/end['wall_ns'],
                 ns_per_call=by_call,strict_first8=report['first8'],
                 irq24=last['irq']['24'],reads=end['reads'],wakes=last['wakes'])
    if trace=='meter':
        assert json.loads((OUT/'cost-stock.json').read_bytes())==events
    else:
        saved(OUT/('cost-'+trace+'.json'), (json.dumps(events,indent=2)+'\n').encode())
    return meta,end,summary


def preview():
    m,b,x=host('stock26','meter')
    n,a,y=host('fast26','fast')
    assert m==dict(n,trace='meter') and m['profile']=='stock' and m['mode']=='original'
    assert a['screenshots'].keys()==b['screenshots'].keys()
    equal=[k for k in b['screenshots'] if a['screenshots'][k]==b['screenshots'][k]]
    assert 'consent' in equal
    report=dict(meter=x,fast=y,hits=a['preview'],same_screen_sha256=equal,
        wall_change_pct=(y['wall_s']/x['wall_s']-1)*100,cpu_change_pct=(y['cpu_s']/x['cpu_s']-1)*100,
        scope='Matched stock input and instruments. One boot per host path. Phases and host load may vary.')
    saved(OUT/'host.json',(json.dumps(report,indent=2)+'\n').encode())
    print('host',x['wall_s'],y['wall_s'],x['strict_first8'],y['strict_first8'],equal)


def appearance():
    result={}
    for tag in ('stock26','base26','basic26'):
        wd,meta,end,report=read(tag)
        data=(wd/'consent.png').read_bytes()
        result[tag]=dict(profile=meta['profile'],mode=meta['mode'],strict_first8=report['first8'],
                         consent_sha256=sha256(data).hexdigest(),R=report['request'])
    a,b,c=[r['consent_sha256'] for r in result.values()]
    assert a==c and a!=b and meta['mode']=='basic' and meta['profile']=='base'
    for tag in ('base26','basic26'):
        saved(OUT/('consent-'+tag+'.png'),(ROOT/('compare89'+tag)/'consent.png').read_bytes())
    saved(OUT/'consent.json',(json.dumps(result,indent=2)+'\n').encode())
    print('appearance',c,report['first8'])


if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    import sys
    for cmd in sys.argv[1:]:
        {'preview':preview,'appearance':appearance}[cmd]()
