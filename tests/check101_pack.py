"""Private PC-only AV99 pack measurements. No installer or media writer."""
from hashlib import sha256
import json
from pathlib import Path

from check99_startup import DOC, trace, cost, make, PIN, PIN99, verify, build, xor
from check99_fit import margin, occupied, PROBE
from oasis101_pack import optimize

LAB = Path(__file__).resolve().parents[2]/'Workspace/astra92'


def run():
    from zopfli import zlib as encoder
    from zopfli import zopfli
    if (not __debug__ or LAB.resolve()!=LAB or
        sha256(Path(zopfli.__file__).read_bytes()).hexdigest()!=
        '1f26ea1db2160e928f3cf0a2f07beb3a694ba82a0249005e3cdc24fbf03f7f18'):
        raise ValueError('require pinned private PC encoder')
    control=json.loads((DOC/'rear98-screens.json').read_bytes())
    early,rear=trace('Enhanced',control['old'])
    assert (early,rear)==trace('Media',control['media'])
    before,after,base=make()
    assert sha256(base.data).hexdigest()==PIN and len(before)==len(after)
    linked=build(base,xor)
    assert sha256(linked).hexdigest()==PIN99
    outputs=optimize(base,linked,PIN99,early,lambda b:encoder.compress(b,numiterations=5))
    code=sum(occupied(PROBE).values())
    report={}
    for label,(data,links) in zip(('ordered','direct'),outputs,strict=True):
        pin=sha256(data).hexdigest()
        rows=verify(data,pin,base)
        report[label]=dict(sha256=pin,bytes=len(data),linked=links,rows=len(rows),
                           consent=cost(early,base,rows),rear=cost(rear,base,rows),
                           budget=margin(len(data),code,0))
        path=LAB/('av101-'+label+'.pc')
        if path.exists():
            assert path.resolve()==path and path.read_bytes()==data
        else:
            with path.open('xb') as f:
                f.write(data)
            assert path.read_bytes()==data
    assert report['direct']['consent']['links']==0
    assert not any(row['rear']['matched'] for row in report.values())
    return dict(physical=False,virtual_ce=False,installed=False,baseline=PIN99,probe_bytes=code,
                iterations=5,profiles=report)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
