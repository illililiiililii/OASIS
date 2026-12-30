"""Read back both virtual A010 installs and account for every post-marker write."""
from collections import Counter
from hashlib import sha256
import json

from check98_repeat import RUN, DOC, SEED, source, lab, mount, v, read_files, read_sectors, review, PRIOR
from check89_layout import runs, describe, TARGET
from check89_tail import analyze
from oasis29_interlock import LIMIT, END

TRACE = '263e47f9b8b314ec2b56cf028b20752279bb33f2c77a79883fcd1ee5053c86a6'
APPLIED = 'f43704a04184c0fcb8557e797fd216debf98ccbc668f47a22a0be2b1783d75e1'


def partition(chain, expected, checkpoint):
    budget = checkpoint['budget']['0']
    with (lab.hold(lab.STOCK,lab.MEDIA,chain) as free,
          lab.MEDIA.open('rb') as usb, lab.STOCK.open('rb') as disk):
        image = v.AppPartitionOverlay(usb,disk)
        parts,delta = read_sectors(image,chain)
        with mount(image,parts,delta,0) as fs:
            assert read_files(fs)==expected
            occupied,files,dirs = set(),{},{}
            for directory,paths in ((True,['/',*fs.walk.dirs('/')]),(False,fs.walk.files('/'))):
                for path in paths:
                    node = fs._get_dir_entry(path)
                    root = node.get_cluster()
                    ids = list(fs.fs.get_cluster_chain(root)) if root else []
                    assert len(ids)==len(set(ids)) and occupied.isdisjoint(ids)
                    assert all(2<=c<END for c in ids)
                    occupied.update(ids)
                    if not directory:
                        assert len(ids)==(node.filesize+511)//512
                    table = dirs if directory else files
                    assert path.casefold() not in table
                    table[path.casefold()] = runs(ids)
            assert len(occupied)*512==budget['final'] and free+len(occupied)==LIMIT-2
            assert files[TARGET]==runs(describe(fs)[0])
    return files,dirs,dict(high_clusters=sum(c>=LIMIT for c in occupied),last=max(occupied))


def compare(a,b):
    assert a.keys()==b.keys()
    return dict(count=len(a),same_layout=sum(a[k]==b[k] for k in a),
                total_extents=[sum(map(len,t.values())) for t in (a,b)],
                more_extents=sum(len(a[k])<len(b[k]) for k in a),
                fewer_extents=sum(len(a[k])>len(b[k]) for k in a))


def run():
    if not __debug__ or RUN.resolve()!=RUN:
        raise ValueError('checked private journals only')
    raw = (DOC.parent/'oasis89/normal-enhanced.json').read_bytes()
    assert sha256(raw.replace(b'\r\n',b'\n')).hexdigest()==PRIOR
    first = json.loads(raw)
    chain,receipt = source('enhanced')
    assert chain[0]==SEED and [h for _,h in chain]==first['pins'] and len(chain)==7
    assert 'synthetic_marker' not in receipt
    second = json.loads((DOC/'rear100-applied.json').read_bytes())
    assert second==json.loads((RUN/'install-applied.json').read_bytes())
    assert second['first_return']==chain[-1][1] and second['physical'] is False
    for phase in ('install-prepared','install-applied'):
        journal = RUN/phase/'writes.bin'
        assert journal.resolve(strict=True)==journal and lab.file_hash(journal)==second[phase]['pin']
        chain.append((journal,second[phase]['pin']))
    assert chain[-1][1]==APPLIED
    expected = review('enhanced')
    assert len(expected)==125
    p,q = (x['install-applied'] for x in (first,second))
    assert chain[2][1]==p['pin']
    a,d,low = partition(chain[:3],expected,p)
    b,e,high = partition(chain,expected,q)
    assert [list(r) for r in b[TARGET]]==q['media']['runs']
    proof = analyze(chain,TRACE)
    assert proof['journal']==APPLIED
    return dict(physical=False,phases=['first_install_applied','second_install_applied'],
                geometry=[low,high],files=compare(a,b),directories=compare(d,e),media=[a[TARGET],b[TARGET]],
                space=[x['budget']['0'] for x in (p,q)],
                second_tail=proof,tail_counts=Counter(s['owner'] for s in proof['steps']))


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
