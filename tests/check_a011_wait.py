"""Read-only comparison of the actual MMC requests before camera artwork 674."""
from hashlib import sha256
import json
from check96_acquisition import ROOT,DOC
from check89_layout import runs
from check89_live import lab

TRIALS=('rear96Matched96Stock26','rear96Matched96A010UndoEnhanced26',
        'rear96Matched97A010UndoLinear26','a011-r1-camera','a011-r1-undo-camera')


def inspect(row):
    key=row['key']
    path=ROOT/('rear96'+key)/('compare89sync'+key)
    assert path.resolve(strict=True)==path
    context=(path/'input89.json').read_bytes()
    assert sha256(context).hexdigest()==row['context']
    assert sha256((path/'rear86.jsonl').read_bytes()).hexdigest()==row['trace']
    meta=json.loads(context)
    assert meta['runs']==row['runs'] and meta['profile']==row['profile'] and not meta['physical']
    assert row['map_ready'] and row['returned'] and row['full']['during']
    name,target,t=row['inputs'][2]
    assert name=='rear' and target==26000000 and 0<=t-target<100000
    record=row['record674']
    begin,end=record['request_span']
    fat=lab.DISK_START_LBA+2048+3072
    clusters=[k for a,n in row['runs'] for k in range(a,a+n)]
    assert len(clusters)==len(set(clusters))==152767
    data=fat+2*4608
    art={data+c-2 for c in clusters[record['first']:record['last']+1]}
    assert len(art)==record['observed_sectors']==1501
    raw=(path/'mmc89.json').read_bytes()
    earlier=set()
    fat_requests=[]
    observed={}
    times=[]
    for tick,lba,n,_,_ in json.loads(raw):
        offset=tick-t
        if offset>=row['full']['tick']:continue
        assert n>0
        for block in range(lba,lba+n):
            if fat<=block<data:
                if offset<0:earlier.add(block-fat)
                elif offset<begin:fat_requests.append((offset,block-fat))
            if offset>=0 and block in art:
                times.append(offset)
                observed[block]=offset
    assert [min(times),max(times)]==[begin,end] and observed.keys()==art
    blocks=[b for _,b in fat_requests]
    ticks=[ts for ts,_ in fat_requests]
    assert ticks==sorted(ticks)
    return dict(key=key,mmc=sha256(raw).hexdigest(),extents=len(row['runs']),
                first8=row['first8'],black=row['black_dma'],before=begin,reading=end-begin,
                after=row['full']['tick']-end,full=row['full']['tick'],
                distinct=len(set(blocks)),reread_since_boot=len(earlier.intersection(blocks)),
                fat_runs=runs(blocks),fat_span=[ticks[0],ticks[-1]] if ticks else [],
                longest_interval=max((b-a for a,b in zip(ticks,ticks[1:])),default=0))


def run():
    if not __debug__:raise ValueError('checked recordings required')
    rows=[]
    for path in TRIALS:
        r=json.loads((DOC/(path+'.json')).read_bytes())
        rows.append(r.get('observation',r))
    for row in rows:
        assert [i[:2] for i in row['inputs']]==[i[:2] for i in rows[0]['inputs']]
        assert row['record674']['sha256']==rows[0]['record674']['sha256']
        assert row['full']['warning']+row['full']['guide']==23223
    stock,_,_,_,undo=rows
    assert undo['dispatcher']==stock['dispatcher'] and undo['files']==stock['files']==119
    assert all(undo['screens'][k]==stock['screens'][k] for k in ('map','after','back'))
    result=[inspect(row) for row in rows]
    delta={k:result[-1][k]-result[0][k] for k in ('before','reading','after','full')}
    assert sum(delta[k] for k in ('before','reading','after'))==delta['full']
    return dict(physical=False,rate=32768,profiles=result,undo_minus_stock=delta)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
