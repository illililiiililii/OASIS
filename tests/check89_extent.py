"""Compare journaled FAT sectors, not an estimated count of physical seeks."""
import json
from hashlib import sha256
from check89_layout import runs, plan
from check89_live import ROOT,lab
from oasis88_package import DOC

OUT=DOC/'oasis89'


def expand(extents):
    return [c for start,n in extents for c in range(start,start+n)]


def measure(tag):
    wd=ROOT/tag
    meta=json.loads((wd/'input89.json').read_bytes())
    proof=meta['layout_proof']
    start=proof['after'][0][0]
    orig=expand(proof['before'])
    chain=plan(orig,start,meta['mode'])
    assert chain==expand(meta['runs'])==expand(proof['after'])
    assert len(meta['runs'])==27
    case=json.loads((OUT/(tag+'.json')).read_bytes())
    seek=json.loads((OUT/(tag+'-seek.json')).read_bytes())
    assert case['hash']==sha256((wd/'rear86.jsonl').read_bytes()).hexdigest()
    assert case['input']==meta['at']==20_000_000 and meta['profile']=='visit'
    assert case['mode']==meta['mode']==seek['mode']
    fat0=lab.DISK_START_LBA+2048+3072
    data0=fat0+2*4608-2
    order={c+data0:i for i,c in enumerate(chain)}
    assert len(order)==152767
    left=case['request']
    right=left+case['full']['tick']
    early=[]
    sectors=[]
    for tick,lba,n,k,_ in json.loads((wd/'mmc89.json').read_bytes()):
        if tick<left and k:
            early.extend(order[x] for x in range(lba,lba+n) if x in order)
        if left<=tick<right:
            sectors.extend(i-fat0 for i in range(lba,lba+n) if fat0<=i<fat0+4608)
    assert len(sectors)==seek['fat_reads']
    after=sum(n for _,n in runs(chain)[:9])
    expected={c//128 for c in chain[after:]}
    return meta, sorted(chain), dict(tag=tag,journal=case['hash'],logical_end=after,
                    max_boot_sector=max(early),scan_prediction=len(expected),sectors=len(sectors),
                    unique=len(set(sectors)),expected_not_seen=sorted(expected-set(sectors)),
                    unexpected=sorted(set(sectors)-expected),fat_host_trace=seek['FAT'],
                    full=case['full'],elapsed_after_dma=case['full']['tick']-case['bus']['dma'],
                    verified=case['first8'])


def main():
    x,a,first=measure('compare89cuts')
    y,b,second=measure('compare89shift20')
    for k in ('pins','at','files','trace','preference','profile','physical'):
        assert x[k]==y[k]
    for k in ('allocation','parent_sector','before','files'):
        assert x['layout_proof'][k]==y['layout_proof'][k]
    assert x['runs'][0]==y['runs'][0] and a==b and not x['physical']
    assert first['scan_prediction']==172 and second['scan_prediction']==236
    assert first['max_boot_sector']<second['logical_end']
    test=dict(identical_allocation=x['layout_proof']['allocation'],start=x['runs'][0][0],
              breaks=26,cases=[first,second])
    data=(json.dumps(test,indent=2)+'\n').encode()
    dest=OUT/'extent.json'
    if dest.exists():
        assert dest.read_bytes()==data
    else:
        with dest.open('xb') as f: f.write(data)
    for case in test['cases']:
        print(case['tag'],case['sectors'],case['unique'],case['elapsed_after_dma'],
              len(case['unexpected']),len(case['expected_not_seen']))


if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    main()
