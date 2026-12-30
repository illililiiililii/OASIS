"""Preserve the first-eight result and separately count fully black and partial fields."""
from hashlib import sha256
import json
import sys

from check181_rear import CONTROL,ROOT,TAG,digest
from oasis75_camera import acquisition,STOCK_PRIMARY


def report(n):
    if not __debug__ or not n.isascii() or not n.isdecimal() or not n.startswith('181'):
        raise ValueError('checked PC64 rear recording required')
    dest=ROOT/('rear'+n)
    evidence=json.loads((dest/'rear181.json').read_bytes())
    for name,folder in [('pc52',CONTROL),('pc64',dest/TAG)]:
        item=evidence[name]
        trace=folder/'rear86.jsonl'
        assert item['sha256']==digest(trace)
        rows=list(map(json.loads,trace.read_bytes().splitlines()))
        clear,=[row for row in rows if row['event']=='clear']
        samples=[r for r in rows if r['event']=='camera75']
        assert len(samples)==128 and item['pairs']==64 and item['first8']=='pass'
        first,=acquisition([rows[0],*samples[:16],clear])
        whole,=acquisition([rows[0],*samples,clear])
        assert first['pairs']==8 and whole['pairs']==64
        assert whole['first_ticks']==first['first_ticks']==item['first']['tick']==item['full']['tick']
        empty=sha256(bytes(800*480*2)).hexdigest()
        black=item['first']['seq']-1
        assert [r['primary565'] for r in samples]==[empty]*(2*black)+[STOCK_PRIMARY]*(128-2*black)
        assert len(first['numbers'])==8-black and item['full']['warning']+item['full']['guide']==23223
        ticks=samples[0]['tick75']-rows[0]['ticks']
        item.update(black_dma=black,partial=0,first8_numbers=first['numbers'],
                    first_dma_ticks=ticks,first_dma_s=round(ticks/32768,6),
                    from_dma_to_full_s=round((whole['first_ticks']-ticks)/32768,6))
        assert item['returned'] and item['screens']['after']==item['screens']['back']
    assert all(evidence['pc52']['screens'][k]==evidence['pc64']['screens'][k] for k in
               ('map','after','back','consent'))
    return evidence


if __name__=='__main__':
    print(json.dumps(report(*sys.argv[1:]),indent=2))
