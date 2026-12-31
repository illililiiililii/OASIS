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


def return_pixels(row):
    """Navigation ready and a pixel-identical pre-reverse screen are separate properties."""
    from io import BytesIO
    from PIL import Image,ImageChops
    from check96_acquisition import ROOT
    key=row['key']
    root=ROOT/('rear96'+key)/('compare89sync'+key)
    assert root.resolve(strict=True)==root
    frames={}
    for label in ('map','after','back'):
        p=root/(label+'.png')
        assert p.resolve(strict=True)==p
        raw=p.read_bytes()
        assert sha256(raw).hexdigest()==row['screens'][label]
        with Image.open(BytesIO(raw)) as image:
            assert image.size==(800,480)
            frames[label]=image.convert('RGB')
    def changed(a,b):
        diff=ImageChops.difference(frames[a],frames[b])
        return sum(c!=(0,0,0) for c in diff.get_flattened_data())
    return dict(before_to_return=changed('map','back'),after_to_return=changed('after','back'))


def matched_layout(current,previous):
    """Only compare the observed R13 suffix with its corresponding R12 receipt."""
    if not __debug__:raise ValueError('full observation required')
    assert previous['profile'] in ('a011r12-enhanced','a011r12-enhanced-undo')
    assert current['profile']==previous['profile'].replace('r12','r13')
    assert current['files']==previous['files'] and current['dispatcher']==previous['dispatcher']
    assert current['runs']==previous['runs']
    assert all(current['record674'][k]==previous['record674'][k]
               for k in ('offset','first','last','length','sha256'))
    return dict(first8=[r['first8'] for r in (previous,current)],
                black=[r['black_dma'] for r in (previous,current)],
                first_delta=current['first']['tick']-previous['first']['tick'],
                full_delta=current['full']['tick']-previous['full']['tick'],
                same_screens={k:current['screens'][k]==previous['screens'][k]
                              for k in ('map','after','back','camera','consent')})


def run(*,r13=False):
    if not __debug__:raise ValueError('strict comparisons only')
    rows=[]
    measurements=[]
    result={}
    sources=SOURCES
    if r13:
        sources=(SOURCES[0],*SOURCES[3:],
                 ('a011-r13-camera','MatchedA011R13Enhanced26','a011r13-enhanced',125),
                 ('a011-r13-undo-camera','MatchedA011R13EnhancedUndo26','a011r13-enhanced-undo',119))
    for name,key,profile,count in sources:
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
    if r13:
        stock,prior,prior_undo,enhanced,undo=rows
        assert prior_undo['dispatcher']==undo['dispatcher']==stock['dispatcher']
        assert all(stock['screens'][k]==undo['screens'][k] for k in ('map','after','back','consent'))
        from check_a011_rear_seek import observe
        walks=[]
        for item,row in zip((sources[0],sources[2],sources[4]),(stock,prior_undo,undo),strict=True):
            walk,actual=observe(item[0])
            assert actual==row and walk['mmc']==result[row['profile']]['mmc']
            walks.append(walk)
        return dict(physical=False,release=False,rate=32768,profiles=result,
                    stock_and_restore_walks=walks,
                    installed=matched_layout(enhanced,prior),restored=matched_layout(undo,prior_undo),
                    screen_changes={r['profile']:return_pixels(r) for r in rows})
    stock,old,base,enhanced,undo=rows
    assert base['dispatcher']==old['dispatcher'] and undo['dispatcher']==stock['dispatcher']
    assert base['runs']==old['runs']==stock['runs']
    assert all(stock['screens'][k]==undo['screens'][k] for k in ('map','after','back','consent'))
    return dict(physical=False,release=False,rate=32768,profiles=result,
                base_minus_a010=delta(measurements[2],measurements[1]),
                enhanced_minus_base=delta(measurements[3],measurements[2]))


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--r13']):raise ValueError('fixed receipts only')
    print(json.dumps(run(r13=bool(sys.argv[1:])),indent=2,allow_nan=False))
