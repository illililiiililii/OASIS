"""Repeated full A010 normal-menu installs. Cold file ownership and staging limits."""
from hashlib import sha256
import json

from check100_layout import DOC, RUN, PRIOR, source, review, lab, SEED, APPLIED
from check97_rollback_space import inspect_overlay, BLOCKS, END, TARGET
from oasis29_interlock import FLOOR, LIMIT


def inspect():
    if not __debug__ or RUN.resolve()!=RUN or lab.disk_usage(lab.WORK).free<14<<30:
        raise ValueError('checked private journals only')
    proof=(DOC.parent/'oasis89/normal-enhanced.json').read_bytes()
    assert sha256(proof.replace(b'\r\n',b'\n')).hexdigest()==PRIOR
    chain,receipt=source('enhanced')
    assert chain[0]==SEED and len(chain)==7 and 'synthetic_marker' not in receipt
    assert [h for p,h in chain]==json.loads(proof)['pins']
    two=json.loads((DOC/'rear100-cold.json').read_bytes())
    assert two==json.loads((RUN/'install-cold.json').read_bytes())
    assert two['first_return']==chain[-1][1] and not two['physical']
    for k in ('install-prepared','install-applied','install-cold'):
        f=RUN/k/'writes.bin'
        assert f.resolve(strict=True)==f and lab.file_hash(f)==two[k]['pin']
        chain.append((f,two[k]['pin']))
    assert chain[-2][1]==APPLIED
    expected=review('enhanced')
    direct=json.loads((DOC/'rear101-arm.json').read_bytes())
    units=direct['linked']['clusters']+(sum(direct['allocated_sections'].values())+511)//512
    assert units==4006 and len(expected)==125
    rows=[]
    for js in (chain[:4],chain):
        x=inspect_overlay(js,expected)
        if not rows:
            assert x==json.loads((DOC/'rear97-space.json').read_bytes())['rows']['enhanced']
        assert x['media']==expected[TARGET].hex() and x['clusters']==BLOCKS
        used=END-2-x['free']
        # Never treat total BPB free space as an installation budget.
        ceiling=LIMIT-2-FLOOR-used
        rows.append(dict(observed=x,used=used,cold_budget=ceiling,
                         full_copy_headroom=ceiling-BLOCKS,
                         direct_cold_headroom=ceiling-units,
                         direct_extent_available=x['largest']>=units))
    assert [r['observed']['runs'] for r in rows]==[17,13]
    assert all(r['full_copy_headroom']<0 for r in rows)
    return dict(physical=False,cold_only=True,admission=False,
                full_clusters=BLOCKS,direct_with_probe=units,rows=rows)


if __name__=='__main__':
    print(json.dumps(inspect(),indent=2))
