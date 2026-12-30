"""Read the completed 26M traces only. Do not call the display, FAT writer or guest."""
from hashlib import sha256
import json
from check96_acquisition import DOC, ROOT
from check96_matched import PREF, STEPS, seek


def one(suffix):
    key='Matched96'+suffix+'26'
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


if __name__=='__main__':
    print(json.dumps(compare(),indent=2))
