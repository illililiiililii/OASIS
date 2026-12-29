"""Tie the remaining PC52 black frames to CE notification, window and copy times."""
from hashlib import sha256
import json
from check89_camera import ROOT,explain,complete,DOC
from check89_path import timeline
from check94_camera import STEPS
from check93_cam93 import STATUS_PIN

def report():
    if not __debug__:
        raise ValueError('checks required')
    evidence=json.loads((DOC/'oasis90/camera95-media.json').read_bytes())
    records=[]
    for suffix,old in zip(('93Base26','93Early26','95Media26'),evidence['desktop'],strict=True):
        tag='compare89syncDesktop'+suffix
        folder=ROOT/tag
        meta=json.loads((folder/'input89.json').read_bytes())
        assert meta['layout_proof']['renderer']['trial']==STATUS_PIN
        assert meta['profile']=='enhanced' and meta['mode']==old['mode']
        raw=(folder/'draw89.json').read_bytes()
        proof=explain(folder)
        assert proof['hash']==old['trace'] and proof['bus']==old['bus'] and proof['returned']
        assert proof['full']==old['full'] and complete(proof['full'])
        assert proof['first8']==old['first8'] and proof['first_image']==old['first_image']
        assert [(e,t)for e,t,_ in proof['completion']['operator89']]==STEPS
        proof['draw']=[list(r)for r in proof['draw']]
        phases=timeline(tag,meta,proof,raw)
        assert phases['api']=='BitBlt' and phases['source']==sha256(raw).hexdigest()
        dma=phases['dma']
        full=proof['full']['tick']
        fields=[(r['seq'],r['tick75']-proof['request'])for r in
                map(json.loads,(folder/'rear86.jsonl').read_bytes().splitlines())
                if r['event']=='camera75' and r['edge']=='dma' and r['tick75']<=proof['request']+full]
        assert fields[0]==(1,dma) and fields[-1]==(proof['full']['seq'],full)
        assert [i for i,_ in fields]==list(range(1,1+len(fields)))
        calls=phases['calls']
        records.append(dict(**phases,fields=len(fields),first_four=fields[:4],
                            last_read_674=old['record674']['request_span'][1],
                            post_dma_reads=proof['post_dma']['requests'],
                            first_call_minus_dma=calls['0x53780']-dma,
                            before_blit=calls['0x790e0']-dma,first_full_minus_blit_return=full-calls['0x79104']))
    assert len({r['program']for r in records})==1
    assert all(r['last_read_674']<r['dma'] and not r['post_dma_reads'] for r in records[1:])
    return dict(unit='32768 ticks per CE second',trials=records)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
