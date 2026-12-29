"""Use the actual PC52 bt-media95 launcher path in a private, disconnected guest."""
import json
import re
import sys

from check95_media import ROOT,audit
from check95_av import run


def receipt(number,letter):
    panel=audit(number,letter)
    output=(ROOT/('av95'+letter+'.out')).read_bytes().splitlines()
    assert output[0].startswith(b'seed ready bt-status ') and output[1]==b'prompt94 ready'
    assert output[2].startswith(b'media95 ') and sum(s.startswith(b'media95 ')for s in output)==1
    assert not any(s.startswith((b'reads95 ',b'scan95 ',b'rear94 '))for s in output)
    cost=re.fullmatch(rb'media95 149463 ([0-9]+\.[0-9]{1,3})',output[2])
    assert cost and float(cost[1])>0
    return dict(panel=panel,prepare_s=float(cost[1]),seed=output[0].decode('ascii'))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('checks required')
    if sys.argv[1:2]==['audit']:
        print(json.dumps(receipt(*sys.argv[2:]),indent=2,allow_nan=False))
    else:
        number,mode=sys.argv[1:]
        if mode not in ('absent','rf'):
            raise ValueError('explicit control required')
        run(number,mode,media=True)
