"""PC stock vs two successive menu returns. Bind actual FAT placement to display timing."""
from hashlib import sha256
import json
import sys

from check_a011_camera import milestones,R14
from check_a011_lineage import HOME,ORDER,R13,R13_RETURN,SECOND_RETURN,SEED,read_receipt,verify_origin
from check_a011_rear_seek import observe
from check_a011_rear_set import delta,return_pixels,same_contact
from check_a011_wait import ROOT,DOC,inspect

CASES=(('rear96Matched96Stock26','Matched96Stock26','stock'),
       ('a011-r13-undo-camera','MatchedA011R13EnhancedUndo26','a011r13-enhanced-undo'),
       ('a011-r13-repeat-undo-camera','MatchedA011R13EnhancedUndoRepeat26','a011r13-enhanced-repeat-undo'))


CASES14=tuple(tuple(v.replace('r13','r14').replace('R13','R14') for v in row) for row in CASES)


def inputs14():
    from check_a011_r14_receipts import verify
    pins=[]
    for i in (1,2):
        saved=DOC/f'a011-r14-c{i}-restore.json'
        audit=verify(f'cycle{i}','restore')
        assert saved.resolve(strict=True)==saved and json.loads(saved.read_bytes())==audit
        assert audit['origin']==(pins[0] if i==2 else None)
        pins.append(audit['rows'][-1]['receipt'])
    assert len(set(pins+[R13_RETURN,SECOND_RETURN]))==4
    return pins


def contexts(version=R13,*,verified_pins=None):
    if version not in (R13,R14):raise ValueError('unknown menu return')
    cases=CASES if version==R13 else CASES14
    receipts=[R13_RETURN,SECOND_RETURN] if version==R13 else inputs14()
    if not __debug__:raise ValueError('full checks required')
    if verified_pins is not None:verified_pins.extend(receipts)
    chain=[SEED[1]]
    proof=None
    first=None
    result=[]
    for i,(_,key,profile) in enumerate(cases):
        root=ROOT/('rear96'+key)/('compare89sync'+key)
        path=root/'input89.json'
        assert path.resolve(strict=True)==path
        raw=path.read_bytes()
        info=json.loads(raw)
        if i:
            folder=HOME/(version+'-enhanced-cycle'+str(i))
            row,pin=read_receipt(folder,'restore-cold','enhanced',version)
            assert pin==receipts[i-1]
            verify_origin(row,proof)
            chain.extend(row[p]['pin'] for p in ORDER)
            end=row['restore-cold']
            assert end['cold_menu'] and not end['raw']['differing'] and end['raw']['members']==119
            assert end['overlay_sectors'][:2]==[0,0] and end['media']['runs']==info['runs']
            proof=dict(receipt=pin,pins=chain.copy(),media=end['media'])
        else:
            first=info
        bind(info,profile,chain,first)
        result.append(sha256(raw).hexdigest())
    return result


def bind(data,profile,chain,stock):
    if (data['physical'] is not False or data['files']!=119 or data['profile']!=profile or
            data['mode']!='original' or data['layout_proof'] is not None or data['at']!=26000000 or
            data['pins']!=chain or data['preference']!=stock['preference'] or
            data['dispatcher']!=stock['dispatcher']):
        raise ValueError('different control, placement or journal lineage')


def suffix(layout,high):
    """Model only. FAT sectors of all extents after the highest observed data read."""
    if high<0 or any(a<2 or n<1 for a,n in layout):
        raise ValueError('invalid extent or missing read')
    end=0
    for i,(_,n) in enumerate(layout):
        end+=n
        if high<end:break
    else:raise ValueError('outside file')
    expected=[]
    for a,n in layout[i+1:]:
        expected.extend(range(a//128,(a+n-1)//128+1))
    return end,expected


def before_contact(row,measure):
    from check_a011_wait import lab,runs
    key=row['key']
    trace=(ROOT/('rear96'+key)/('compare89sync'+key)/'mmc89.json').read_bytes()
    assert sha256(trace).hexdigest()==measure['mmc']
    base=lab.DISK_START_LBA+2048+3072+9216
    layout=row['runs']
    logical={base+c-2:i for i,c in enumerate(c for a,n in layout for c in range(a,a+n))}
    assert len(logical)==152767
    high=-1
    for tick,lba,count,_,_ in json.loads(trace):
        if tick>=row['inputs'][2][2]:continue
        for block in range(lba,lba+count):
            high=max(high,logical.get(block,-1))
    end,expected=suffix(layout,high)
    observed=[s for a,n in measure['fat_runs'] for s in range(a,a+n)]
    return dict(max_logical=high,extent_last=end-1,tail_clusters=len(logical)-end,
                expected_fat_runs=runs(expected),observed=len(observed),
                exact_sequence=expected==observed)


def compare(version=R13):
    cases=CASES if version==R13 else CASES14
    rows=[]
    results=[]
    pins=[]
    for (name,key,profile),context in zip(cases,contexts(version,verified_pins=pins),strict=True):
        walk,row=observe(name)
        assert (row['profile'],row['key'],row['context'])==(profile,key,context)
        rows.append(row)
        same_contact(row,rows[0])
        events=milestones(row)
        measure=inspect(row)
        assert events['full']==measure['full']==walk['full']
        assert events['first8']==walk['first8']==measure['first8']==row['first8']
        assert events['black_dma']==measure['black'] and walk['mmc']==measure['mmc']
        if name!=cases[0][0]:
            saved=json.loads((DOC/(name+'.json')).read_bytes())
            assert not saved['release'] and saved['observation']==row and saved['milestones_32768hz'][-1]==events
            assert saved['delta_ticks']['full']==measure['full']-results[0]['timing']['full']
            assert saved['copy']['verdict']==events['first8'] and saved['copy']['first_dma']==events['dma']
        results.append(dict(context=context,events=events,timing=measure,walk=walk,
                            return_pixels=return_pixels(row),suffix_model=before_contact(row,measure),
                            matches_stock={s:row['screens'][s]==rows[0]['screens'][s]
                                           for s in ('map','back','after','consent')}))
    def difference(a,b):
        return dict(ticks=delta(results[a]['timing'],results[b]['timing']),
                    pre_art_gap=results[a]['walk']['pre_art_gap']-results[b]['walk']['pre_art_gap'],
                    black=rows[a]['black_dma']-rows[b]['black_dma'])
    return dict(version=version,physical=False,release=False,hz=32768,returns=pins,
                cases=results,first_vs_stock=difference(1,0),second_vs_stock=difference(2,0),
                second_vs_first=difference(2,1))


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--r14']):raise ValueError('fixed recordings only')
    print(json.dumps(compare(R14 if sys.argv[1:] else R13),indent=2,allow_nan=False))
