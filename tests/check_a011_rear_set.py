"""Same map-ready input across stock, base, enhanced and normal menu rollback."""
from hashlib import sha256
import json
import sys

from check_a011_camera import milestones
from check_a011_wait import DOC, inspect

SOURCES=(
    ('rear96Matched96Stock26','Matched96Stock26','stock',119),
    ('rear96Matched96A010Base26','Matched96A010Base26','base',125),
    ('a011-r12-base-camera','MatchedA011R12Base26','a011r12-base',125),
    ('a011-r12-camera','MatchedA011R12Enhanced26','a011r12-enhanced',125),
    ('a011-r12-undo-camera','MatchedA011R12EnhancedUndo26','a011r12-enhanced-undo',119),
)


def same_contact(row,stock):
    if not __debug__:raise ValueError('strict rear comparisons only')
    assert row['physical'] is False and row['map_ready'] and row['returned']
    assert row['pairs']==64 and row['first8']
    assert row['record674']['sha256']==stock['record674']['sha256']
    assert [a[:2] for a in row['inputs']]==[b[:2] for b in stock['inputs']]
    assert all(0<=tick-goal<100000 for _,goal,tick in row['inputs'])
    assert row['inputs'][2][:2]==['rear',26000000]
    assert row['full']['during'] and row['full']['seq']<=row['pairs']
    assert (row['full']['warning'],row['full']['guide'])==(8005,15218)


def delta(observed,control):
    out={k:observed[k]-control[k] for k in ('before','reading','after','full')}
    assert sum(out[k] for k in ('before','reading','after'))==out['full']
    return out


def run():
    if not __debug__:raise ValueError('strict comparisons only')
    rows=[]
    measurements=[]
    result={}
    for name,key,profile,count in SOURCES:
        raw=(DOC/(name+'.json')).read_bytes()
        saved=json.loads(raw)
        row=saved.get('observation',saved)
        assert (row['key'],row['profile'],row['files'])==(key,profile,count)
        rows.append(row)
        same_contact(row,rows[0])
        m=milestones(row)
        data=inspect(row)
        measurements.append(data)
        assert m['full']==data['full']==row['full']['tick']
        assert m['first8']==data['first8']==row['first8']
        if 'observation' in saved:
            assert saved['release'] is False and saved['milestones_32768hz'][-1]==m
            assert saved['delta_ticks']['full']==m['full']-measurements[0]['full']
            if saved['copy'] is not None:
                assert saved['copy']['verdict']==row['first8']
                assert saved['copy']['first_dma']==m['dma']
        screens=row['screens']
        result[profile]=dict(report=sha256(raw).hexdigest(),mmc=data['mmc'],events=m,
            extents=data['extents'],fat_distinct=data['distinct'],fat_repeated=data['reread_since_boot'],
            map_equals_return=screens['map']==screens['back']==screens['after'],
            before=data['before'],reading=data['reading'],after=data['after'],
            delta_stock=delta(data,measurements[0]))
    stock,old,base,enhanced,undo=rows
    assert base['dispatcher']==old['dispatcher'] and undo['dispatcher']==stock['dispatcher']
    assert base['runs']==old['runs']==stock['runs']
    assert all(stock['screens'][k]==undo['screens'][k] for k in ('map','after','back','consent'))
    return dict(physical=False,release=False,rate=32768,profiles=result,
                base_minus_a010=delta(measurements[2],measurements[1]),
                enhanced_minus_base=delta(measurements[3],measurements[2]))


if __name__=='__main__':
    if sys.argv[1:]:raise ValueError('fixed R12 receipts only')
    print(json.dumps(run(),indent=2,allow_nan=False))
