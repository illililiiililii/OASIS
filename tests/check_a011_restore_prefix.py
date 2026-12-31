"""Read-only DiskA replay up to the last returned OASIS chain. No application writes."""
from hashlib import sha256
from io import BytesIO
import json

from audit_gd13my_oem_app import verify_raw_chains
from check_a011_cycle import HOME,ORDER,SEED,lab,read_disk,verify_release
from check_a011_restored_sectors import PINS,R12_PIN,PyFatBytesIOFS
from check_a011_pair import R6,R12,read,folder,app_files,OWNED
from check_a011_readback import record
from check89_early import START,records
from check_a011_lineage import audit_start,verify_origin


def inspect(version,pin,cycle='cycle1'):
    dest,base,origin,_=audit_start('enhanced',version,cycle)
    receipt=dest/'restore-applied.json'
    assert receipt.resolve(strict=True)==receipt and lab.file_hash(receipt)==pin
    report=json.loads(receipt.read_bytes())
    verify_origin(report,origin)
    item=record('enhanced',version)
    assert report['version']==version and report['pins']==item['pins'] and report['profile']=='enhanced'
    assert report['physical'] is False and report['seed']['pin']==SEED[1]
    src=folder('enhanced',version)
    pair=read(src/'USB/GD13MY',tuple(item['archive']))
    changes={p.casefold():len(data) for p,data in app_files(*pair)}
    assert len(changes)==18 and OWNED<changes.keys()
    installed=src/'installed.json'
    assert lab.file_hash(installed)==report['pins'][1]
    files=json.loads(installed.read_bytes())
    assert len(files)==125
    journals=base+[(dest/p/'writes.bin',report[p]['pin']) for p in ORDER[:4]]
    assert all(f.resolve(strict=True)==f for f,_ in journals)
    trace=dest/'restore-applied/oem.mmc'
    assert trace.resolve(strict=True)==trace
    proof=report['restore-applied']['release']
    with lab.hold(lab.STOCK,lab.MEDIA,journals),lab.read_share(trace):
        verify_release(trace.parent/'release.json',proof,lab.file_hash(trace),version)
        disk=read_disk(journals)
        before=verify_raw_chains(disk,512000)
        assert before==report['install-cold']['raw']['owned']+1
        with trace.open('rb') as stream:
            for n,lba,data in records(stream):
                i=(lba-START)*512
                assert 0<=i<=len(disk)-len(data)
                disk[i:i+len(data)]=data
                if n==proof['until']:break
            assert n==proof['until']
    after=verify_raw_chains(disk,512000)
    assert before-after==sum(x['clusters'] for x in proof['events'].values())
    with PyFatBytesIOFS(BytesIO(disk)) as fs:
        expected={p:h for p,h in files.items() if p not in OWNED}
        expected['/install.a']=sha256(bytes([1])).hexdigest()
        paths=list(fs.walk.files('/'))
        assert len(paths)==len(expected)==120
        assert {p.casefold():sha256(fs.readbytes(p)).hexdigest() for p in paths}==expected
        sizes={p.casefold():fs._get_dir_entry(p).filesize for p in paths}
        counts={p:(s+511)//512 for p,s in sizes.items()}
        assert all(sizes[p]==changes[p] for p in changes.keys()-OWNED)
    return dict(version=version,until=n,before=before,after=after,
                returned=before-after,directory_clusters=after-sum(counts.values())),counts


def run():
    if not __debug__:raise ValueError('strict replay only')
    first,a=inspect(R6,PINS[R6])
    second,b=inspect(R12,R12_PIN)
    assert a.keys()==b.keys() and first['until']==second['until']==115
    changed={k:[a[k],b[k]] for k in sorted(a) if a[k]!=b[k]}
    assert sum(y-x for x,y in changed.values())+second['directory_clusters']-first['directory_clusters']==second['after']-first['after']
    return dict(physical=False,applied=False,checkpoints=[first,second],different_cluster_counts=changed)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
