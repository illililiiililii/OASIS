"""Additional .061 fixture evidence. A frame number cannot attest to the AV foreground."""
import json
from pathlib import Path
from oasis75_camera import acquisition
from oasis79_order import read, order, drain

# Only valid for the 800x480 .061 GCF 674 scene used by media79b.
BASELINE = '8351cc4d604a4aa76a86ede93e81bc0b7d632d05ca020979061d2ea5a0ff2b40'


def foreground(rows):
    samples = [r for r in rows if r['event']=='camera75' and r['number'] is not None]
    if not samples:
        raise ValueError('no visible number')
    for s in samples:
        if (s['keys'], s['key'], s['base']) != (360777, 0xf818, BASELINE):
            raise ValueError('stock foreground not preserved')


def report(folder):
    g, d, r = read(folder)
    if r[-1]['event'] != 'end':
        raise ValueError('no final state')
    data = drain(d, r)
    failures = {}
    for label, fn, args in (
        ('original_eight', acquisition, ([s for s in r if s.get('seq', 0) <= 8],)),
        ('all', acquisition, (r,)),
        ('order79', order, (g, d, r)),
        ('foreground80', foreground, (r,)),
    ):
        try:
            fn(*args)
        except ValueError as e:
            failures[label] = str(e)
    data['failures'] = failures
    data['paints'] = [[s['tick'], s['frame']] for s in g
                      if s['kind']=='media' and s['pc']=='0x530c0']
    return data


if __name__ == '__main__':
    import sys
    results = {n: report(Path(n)) for n in sys.argv[1:]}
    print(json.dumps(results, indent=2))
    if not results or any(v['failures'] for v in results.values()):
        sys.exit(2)
