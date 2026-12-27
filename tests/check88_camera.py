"""Diagnose early R at fixed virtual ticks; retain the unmodified 8-pair safety verdict."""
import json
import sys
from hashlib import sha256
from check87_coverage import ROOT,stock85,bands,match85,acquisition
from oasis88_package import DOC


def analyze(tag,raw,upper,guides):
    f=ROOT/('compare'+tag)
    data=(f/'rear86.jsonl').read_bytes()
    rows=list(map(json.loads,data.splitlines()))
    assert rows[0]['edge']=='request'
    t=rows[0]['ticks']
    clear,=[r for r in rows if r['event']=='clear']
    fixed=tag!='88user'
    assert 0<=t-(20000000 if fixed else 26000000)<100000
    assert 0<=clear['ticks']-(21000000 if fixed else 27000000)<100000
    states=[]
    frames=[r for r in rows if r['event']=='camera75']
    evidence=match85(rows,raw,camera88=True)
    for r,s in zip(frames[:len(evidence)],evidence,strict=True):
        n=s['rows']*800+s['column']
        # match85 requires both primary and recomposited LCD digests for each case.
        assert r['video_number']==r['expected']
        if not states or states[-1]['keys']!=r['keys']:
            states.append(dict(ticks=s['tick']-t,seq=s['seq'],edge=s['edge'],keys=s['keys'],
                               warning=sum(i<n for i in upper),guide=sum(i<n for i in guides),
                               displayed=r['number']))
    try:
        acquisition([rows[0],*frames[:16],clear])
    except ValueError as error:
        if str(error) not in ('incomplete stock camera foreground','unverified LCD','missing acquisition evidence'):
            raise
        verdict='FAIL '+str(error)
    else:
        verdict='pass'
    full=next((s for s in states if s['warning']==len(upper) and s['guide']==len(guides)),None)
    end=rows[-1] if rows[-1]['event']=='end' else {}
    ddi=list(map(json.loads,(f/'ddi76.jsonl').read_bytes().splitlines()))
    alloc=next(v for v in ddi if v['op']=='alloc')
    assert alloc['length']==829440 and alloc['pa']==0x84177000
    print(tag,verdict,states,flush=True)
    return dict(source=sha256(data).hexdigest(),request=t,clear=clear['ticks'],states=states,
                allocation=alloc['tick']-t,first_complete=full,after_clear=sum(r['ticks']>clear['ticks'] for r in frames),
                first8=verdict,returned=end.get('returned'),closed=bool(end),unassisted=True)


if __name__=='__main__':
    if not __debug__: raise ValueError('assertions required')
    raw=stock85()
    upper,guides=bands(raw)
    for tag in sys.argv[1:]:
        if tag not in ('87before','87app','88paired','88gear','88release','88user','88visit','88visitb'): raise ValueError('tag')
        data=(json.dumps(analyze(tag,raw,upper,guides),indent=2)+'\n').encode()
        p=DOC/'oasis88'/('camera-'+tag+'.json')
        if p.exists():
            assert data==p.read_bytes()
        else:
            with p.open('xb') as stream:stream.write(data)
