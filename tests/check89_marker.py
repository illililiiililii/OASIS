"""Cross-check .061 marker guard before the six removals. RAM fault injection only."""
import json
import sys
from check89_early import Release,plan,DOC,lab,ROOT,START,records
from check89_cycle import source,expected,factory89,installed_factory89,SELECTIVE


def evaluate(kind):
    if kind in ('base','enhanced'):
        js,_=source(kind)
        witness=json.loads((DOC/'oasis89'/('normal-'+kind+'.json')).read_bytes())
        assert [h for p,h in js]==witness['pins']
        js=js[:-1]
        trace=witness['tail']['trace']
        installed=expected(kind)
    else:
        profile=SELECTIVE[kind]
        js,_=factory89('restore-applied',enhanced=profile)
        installed=installed_factory89(enhanced=profile)
        trace=json.loads((DOC/'oasis89'/(kind+'undo-retained.json')).read_bytes())['pin']
    pr=plan(js[:-1],{k:v.hex() for k,v in installed.items()})
    f=js[-1][0].parent/'oem.mmc'
    ops=[]
    real=Release(pr)
    with lab.read_share(f):
        assert lab.file_hash(f)==trace
        with f.open('rb') as stream:
            for _,k,b in records(stream):
                ops.append((k-START,b))
                real.confirm(*ops[-1])
                if real.complete:break
    assert real.complete and sum(x['clusters'] for x in real.report.values())==5687
    # Preserve byte count, the short name, and the original cluster number.
    # Each mutation must be rejected at its own step before any APP request.
    trials={}
    for n in (1,5,6,7):
        k,data=ops[n-1]
        if n in (1,5):
            assert k==ROOT
            changes=[('attr',11,0x10),('creation',14,1),('access',18,1),
                     ('write-clock',23,0xf8),('write-date',25,0xff)]
        else:
            changes=[('end',4*(pr['marker']%128),1),('reserved',4*(pr['marker']%128)+3,128)]
        for key,offset,mask in changes:
            probe=Release(pr)
            for item in ops[:n-1]:probe.confirm(*item)
            x=bytearray(data)
            at=offset+(pr['slot'] if n in (1,5) else 0)
            x[at]^=mask
            if key=='write-date':x[at-1]=x[at]=0
            try:probe.confirm(k,bytes(x))
            except (AssertionError,ValueError):
                trials[str(n)+'-'+key]='rejected'
            else:trials[str(n)+'-'+key]='accepted'
    return dict(profile=kind,pin=trace,early=len(ops),clusters=5687,trials=trials)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)<2:raise ValueError('local evidence tags only')
    for name in sys.argv[1:]:
        result=evaluate(name)
        print(name,result['early'],[k for k,v in result['trials'].items() if v=='accepted'],flush=True)
        assert set(result['trials'].values())=={'rejected'}
        path=DOC/'oasis89'/(name+'-marker-faults.json')
        data=(json.dumps(result,indent=2)+'\n').encode()
        if path.exists():assert path.read_bytes()==data
        else:
            with path.open('xb') as out:out.write(data)
