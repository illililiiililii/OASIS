"""Compare fresh cold observations with the same ingress and visibility gates."""
import json
from pathlib import Path
from unittest.mock import patch

import check89_seek as seek
import check94_camera as late
import check95_early as early
from check89_camera import complete


def audit(key):
    if not __debug__ or key not in ('Desktop93Base20','Desktop95Media20','Desktop93Base26','Desktop95Media26'):
        raise ValueError('PC52 comparison required')
    mode='original' if 'Base' in key else 'media95'
    dest=Path(__file__).resolve().parents[2]/'Workspace/astra92'/('rear96'+key)
    folder=dest/('compare89sync'+key)
    api=early if key.endswith('20') else late
    label=key if api==early else 'Base' if mode=='original' else 'Media'
    old,prev=api.observe(label,mode)
    assert folder.resolve(strict=True)==folder and dest.parent.name=='astra92'
    with patch.object(api,'ROOT',dest),patch.object(seek,'ROOT',dest):
        now,obs=api.observe(label,mode)
    assert now==old
    assert prev['record674']['sha256']==obs['record674']['sha256']
    times=json.loads((folder/'timing96.json').read_bytes())
    request,clear,end=times['edges']
    assert [x['op'] for x in times['edges']]==['rear','clear','end']
    assert request['tick']==obs['request'] and clear['tick']==obs['clear']<end['tick']
    event=times['frames']
    recorded=[r for r in map(json.loads,(folder/'rear86.jsonl').read_bytes().splitlines())
              if r['event']=='camera75']
    assert len(event)==len(recorded)>=16
    assert all((a['tick'],a['seq'],a['edge'])==(b['ticks'],b['seq'],b['edge'])
               for a,b in zip(event,recorded,strict=True))
    def when(point):
        e,=[r for r in event if (r['seq'],r['edge'])==(point['seq'],point['edge'])]
        assert e['tick']-request['tick']==point['tick']
        return dict(index=point['seq'],edge=point['edge'],ticks=point['tick'],
                    guest_s=round(point['tick']/32768,6),during=e['tick']<clear['tick'],
                    host_s=round((e['host']-request['host'])/1e9,6),
                    cpu_s=round((e['cpu']-request['cpu'])/1e9,6))
    full=obs['full']
    assert obs['returned'] and complete(full)
    assert (full['warning'],full['guide'])==(8005,15218)
    ddi=list(map(json.loads,(folder/'ddi76.jsonl').read_bytes().splitlines()))
    assert [r['op']for r in ddi[:4]]==['alloc']*3+['ba0']
    return dict(key=key,ready=request['ready'],held=clear['tick']-request['tick'],
                first=when(obs['first_image']),full=when(full),passed=obs['first8']=='pass',
                warning=full['warning'],guide=full['guide'],returned=obs['returned'],
                prior=[prev[k]['tick'] for k in ('first_image','full')],
                pictures_match={k:v==prev['screenshots'][k] for k,v in obs['screenshots'].items()},
                allocation_ticks=[r['tick']-request['tick'] for r in ddi[:4]],
                dma=when(dict(seq=1,edge='dma',tick=event[0]['tick']-request['tick'])),
                record674=obs['record674'])


if __name__=='__main__':
    import sys
    print(json.dumps(audit(*sys.argv[1:]),indent=2,allow_nan=False))
