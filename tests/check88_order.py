"""Compare confirmed .061 MMC requests at the missing-marker boundary."""
import sys
import json
from check88_live import paths
from check87_order import window
from oasis88_package import HOME, DOC
from oasis88_field import reference


def applied(kind,action):
    if action=='install':
        return paths(kind,'install-applied')
    if action!='restore':
        raise ValueError('action')
    f=HOME/('return88'+kind+'1')
    summary=json.loads((f/'restore-applied.json').read_bytes())
    assert summary['kind']==kind
    js=paths(kind,summary['phase'])
    js.extend([(f/'fixture.bin',summary['synthetic_marker']['pin']),
               (f/'restore-applied/writes.bin',summary['restore-applied']['pin'])])
    return js


def run(kind,action,pin):
    if not __debug__:
        raise ValueError('enable assertions')
    js=applied(kind,action)
    stats=window(js,inventory88=(kind,reference(kind),pin.lower()))
    data=(json.dumps(stats,indent=2)+'\n').encode()
    out=DOC/'oasis88'/(kind+'-'+action+'-window.json')
    if out.exists():
        assert data==out.read_bytes()
    else:
        with out.open('xb') as f: f.write(data)
    print(kind,action,stats['changes'],stats['absent_before_final'])


if __name__=='__main__':
    run(*sys.argv[1:])
