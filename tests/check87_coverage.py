"""An early partial copy may reveal the scene without either stock warning band."""
from array import array
from hashlib import sha256
import json
from check87_entry import ROOT
from check85_composite import match85,stock85
from oasis75_camera import STOCK_PRIMARY,acquisition

SAMPLES=('before','app','confirm','map39','map43','icon41','icon42','rejoin','tracec','traceg')


def bands(raw):
    if sha256(raw).hexdigest()!=STOCK_PRIMARY:
        raise ValueError('unknown warning artwork')
    occupied=[i for i,x in enumerate(array('H',raw)) if x!=0xf818]
    upper=[i for i in occupied if 10<=i//800<43]
    guides=[i for i in occupied if 186<=i//800<398]
    if upper+guides!=occupied or len(occupied)!=23223 or not upper or not guides:
        raise ValueError('unexpected OEM coverage')
    return upper,guides


def trial(suffix,raw,upper,guides):
    data=(ROOT/('compare87'+suffix)/'rear86.jsonl').read_bytes()
    rows=list(map(json.loads,data.splitlines()))
    if len(rows)!=131 or rows[0]['edge']!='request' or rows[-2]['event']!='clear':
        raise ValueError('incomplete run')
    # Validate the recorded direct plane and recompute each of the 16 composite hashes.
    early=match85(rows,raw)
    states=[]
    for r,s in zip(rows[1:17],early,strict=True):
        n=s['rows']*800+s['column']
        prefix=raw[:2*n]+bytes(len(raw)-2*n)
        if sha256(prefix).hexdigest()!=r['primary565'] or r['video_number']!=r['expected']:
            raise ValueError('cannot attribute to stock copy')
        if n==0 and r['rgb']!=sha256(bytes(800*480*3)).hexdigest():
            raise ValueError('unverified black')
        if not states or n!=states[-1]['copied']:
            states.append(dict(seq=s['seq'],edge=s['edge'],tick_from_request=s['tick']-rows[0]['ticks'],
                copied=n,key=s['keys'],upper=sum(i<n for i in upper),guides=sum(i<n for i in guides),
                composite_number=r['number']))
    if states[0]['copied']!=0 or states[-1]['copied']!=384000:
        raise ValueError('unexpected first or final copy')
    try:
        acquisition(rows[:17]+rows[-2:])
    except ValueError as err:
        if str(err) not in ('incomplete stock camera foreground','unverified LCD','missing acquisition evidence'):
            raise
        verdict='FAIL '+str(err)
    else:
        verdict='pass'
    return dict(observations=states,first8=verdict,source_sha=sha256(data).hexdigest())


def run():
    raw=stock85()
    a,b=bands(raw)
    return dict(upper=len(a),guides=len(b),tests={s:trial(s,raw,a,b) for s in SAMPLES})


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
