"""Capture a white-listed camera run with optional in-process host sampling."""
from check89_live import ROOT,sys,json
from check89_sync import main as trial, PROFILES
from oasis89_stack import Observer


def main(profile):
    if not __debug__ or profile not in PROFILES:
        raise ValueError('pinned PC tests only')
    tag='compare89sync'+profile
    work=ROOT/tag
    if work.resolve()!=work or work.exists():
        raise ValueError('fresh directory required')
    with Observer() as obs:
        trial(profile)
    result=obs.report()
    with (work/'host89.json').open('x',encoding='utf8') as out:
        json.dump(result,out,indent=2)
    print(result['observations'],result['sampler_cpu_ns'],result['modules'][:5],flush=True)


def summarize(profile):
    from hashlib import sha256
    from oasis88_package import DOC
    if not __debug__ or profile not in PROFILES:raise ValueError('pinned PC tests only')
    tag='compare89sync'+profile
    case=ROOT/tag
    assert case.resolve()==case
    data=(case/'host89.json').read_bytes()
    perf=json.loads(data)
    final=(case/'completion89.json').read_bytes()
    run=json.loads(final)
    observed=json.loads((DOC/'oasis89'/(tag+'.json')).read_bytes())
    assert observed['completion']==run
    assert perf['wall_ns']>=run['wall_ns']>0 and perf['main_cpu_ns']>0
    totals=perf['observations']
    assert sum(v for k,v in perf['gap_ms_to_200'])==totals
    assert not perf['overflow'] and 0<=perf['sampler_cpu_ns']<perf['wall_ns']
    for name in ('stacks','direct','modules'):
        assert 0<sum(count for _,count in perf[name])<=totals
    # Quantized thread time is for the entire test. Stack frequencies are
    # wall observations, not a per-instruction CPU cycle measurement.
    result=dict(tag=tag,trace=sha256(data).hexdigest(),completion=sha256(final).hexdigest(),
                counts=totals,wall_ns=perf['wall_ns'],main_ns=perf['main_cpu_ns'],
                collector_ns=perf['sampler_cpu_ns'],direct=perf['direct'][:12],stack=perf['stacks'][:10])
    payload=(json.dumps(result,indent=2)+'\n').encode()
    out=DOC/'oasis89'/(tag+'-host.json')
    if out.exists():assert out.read_bytes()==payload
    else:
        with out.open('xb') as f:f.write(payload)
    print(totals,round(perf['sampler_cpu_ns']/perf['wall_ns'],6),perf['direct'][:6])


if __name__=='__main__':
    if sys.argv[1:2]==['report']:summarize(*sys.argv[2:])
    else:main(*sys.argv[1:])
