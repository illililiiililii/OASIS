"""Read the completed 26M traces only. Do not call the display, FAT writer or guest."""
from hashlib import sha256
import json
from check96_acquisition import DOC, ROOT
from check96_matched import PREF, STEPS, seek


def one(suffix):
    return read_trace('Matched96'+suffix+'26')


def read_trace(key):
    proof=json.loads((DOC/('rear96'+key+'.json')).read_bytes())
    folder=ROOT/('rear96'+key)/('compare89sync'+key)
    assert proof['key']==key and not proof['physical'] and proof['map_ready']
    assert [(op,t) for op,t,_ in proof['inputs']]==STEPS
    _,_,at=proof['inputs'][2]
    meta=(folder/'input89.json').read_bytes()
    assert sha256(meta).hexdigest()==proof['context']
    info=json.loads(meta)
    assert info['preference']==PREF and info['runs']==proof['runs']
    assert sha256((folder/'rear86.jsonl').read_bytes()).hexdigest()==proof['trace']
    full=proof['full']['tick']
    start=seek.lab.DISK_START_LBA+2048+3072
    raw=(folder/'mmc89.json').read_bytes()
    reads=[(t-at,lba,n,rb) for t,lba,n,rb,_ in json.loads(raw) if at<=t<at+full]
    fat=[(tick,lba+i-start) for tick,lba,n,_ in reads for i in range(n)
         if start<=lba+i<start+2*4608]
    assert all(0<=s<4608 for _,s in fat)
    a,b=proof['record674']['request_span']
    assert b<=full and proof['record674']['observed_sectors']==1501
    # Preserve intervals. A time between reads can include other CE tasks.
    span=[fat[0][0],fat[-1][0]] if fat else None
    return dict(runs=len(proof['runs']), trace=sha256(raw).hexdigest(),
                sector_requests=len(reads),sectors=sum(n for _,_,n,_ in reads),
                media_sectors=sum(rb for *_,rb in reads),
                fat_sectors=len(fat),unique_fat_sectors=len({s for _,s in fat}),fat_span=span,
                fat_before_resource=sum(t<a for t,_ in fat),record674=[a,b],full=full,
                after_read=full-b)


def compare():
    if not __debug__:
        raise ValueError('full checks required')
    results={k:one(k) for k in ('Stock','A010Base','A010Enhanced','A010Media',
                               'A010UndoBase','A010UndoEnhanced')}
    old=json.loads((DOC.parent/'oasis89/compare89normalE26-seek.json').read_bytes())
    assert old['profile']=='normalenhanced' and old['input']==26000000
    assert old['run_count']==results['A010UndoEnhanced']['runs']
    return dict(physical=False,tick_hz=32768,matched=results,
                earlier_different_contacts={k:old[k] for k in ('run_count','ticks','fat_reads','first')})


def restored_pair():
    from check97_rollback_layout import CONTROL,TEST,expected_layout,same_input
    from check97_media_pair import phases,read
    if not __debug__:
        raise ValueError('require checked candidate')
    def trial(key,log,copy):
        obs=json.loads((DOC/('rear96'+key+'.json')).read_bytes())
        assert obs['files']==119 and obs['profile']=='normalenhanced'
        assert obs['map_ready'] and obs['returned'] and obs['full']['during']
        assert (obs['full']['warning'],obs['full']['guide'])==(8005,15218)
        folder=ROOT/('rear96'+key)/('compare89sync'+key)
        trace,=read(DOC/(copy+'.json'))
        assert all(sha256((folder/(k+'.png')).read_bytes()).hexdigest()==v
                   for k,v in obs['screens'].items())
        return obs,read_trace(key),phases(obs,folder,log,trace,False)
    a,old,x=trial(CONTROL,'rear96matcheda010undoenhanced1','rear96-copy-undo-enhanced')
    b,new,y=trial(TEST,'rear97undolinear1','rear97-copy-linear')
    assert old==json.loads((DOC/'rear97-io.json').read_bytes())['matched']['A010UndoEnhanced']
    candidate=ROOT/('rear96'+TEST)/('compare89sync'+TEST)/'input89.json'
    same_input(json.loads(candidate.read_bytes()),expected_layout())
    assert a['dispatcher']==b['dispatcher'] and old['runs']==27 and new['runs']==1
    for k in ('sha256','offset','length','observed_sectors'):
        assert a['record674'][k]==b['record674'][k]
    # Attribute elapsed time without counting FAT spans twice. Other CE
    # threads may run during any interval, including resource reads.
    cuts=('first_sector','last_sector','owner','copy_start','full')
    def intervals(v):
        ticks=[0]+[v[k] for k in cuts]
        assert ticks==sorted(ticks)
        return [b-a for a,b in zip(ticks[:-1],ticks[1:],strict=True)]
    saved=[a0-b0 for a0,b0 in zip(intervals(x),intervals(y),strict=True)]
    assert sum(saved)==old['full']-new['full']
    return dict(physical=False,original=old,linear=new,phases=[x,y],
                interval_ticks_saved=dict(zip(cuts,saved,strict=True)),
                ticks_per_second=32768,
                equal_screens={k:a['screens'][k]==b['screens'][k] for k in a['screens']},
                black_dma=[a['black_dma'],b['black_dma']],first8=[a['first8'],b['first8']],
                first_s=[a['first']['guest_s'],b['first']['guest_s']],
                full_s=[a['full']['guest_s'],b['full']['guest_s']],
                delta_s=round((new['full']-old['full'])/32768,6))


if __name__=='__main__':
    import sys
    if sys.argv[1:] not in ([],['--restored']):
        raise ValueError('no external inputs')
    print(json.dumps(restored_pair() if sys.argv[1:] else compare(),indent=2))
