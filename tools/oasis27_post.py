"""OASIS PC postmortem of the .061 cut. Never accept an orphaned volume."""
import json
import mmap
import sys
from hashlib import sha256
from struct import unpack_from
from oasis27_cut import PREPARED
from oasis27_analyze import LAB, analyze
from oasis26_oem import STOCK, ROOT, RUN, file_hash, DISK_START_LBA
from audit_gd13my_oem_app import allocation_stats, reachable_clusters, fat32_inventory
from verify_gd13my_oem_media import iter_partition_journal, installer_stage_passed


def apply(data,path):
    for sector,raw in iter_partition_journal(path,DISK_START_LBA+2048,0xffffffff):
        i=sector-DISK_START_LBA-2048
        if i<524288:
            data[512*i:512*i+512]=raw


def allocated(data, count):
    base=3072*512
    return {i for i in range(2,count+2) if unpack_from('<I',data,base+i*4)[0]&0xfffffff}


def orphan_sets(data,count):
    owned=reachable_clusters(data,count)
    return {i for i in allocated(data,count) if not owned[i]}


def inspect_cut(n):
    if not __debug__ or n not in (3554,3555,6779):
        raise RuntimeError('Unsupported cut')
    folder=RUN/f'retry27-{n}'
    cut=LAB/f'cut-{n}.bin'
    report=json.loads((folder/'report.json').read_bytes())
    seeds=[PREPARED,(cut,file_hash(cut))]
    replay=analyze(folder,seeds)
    assert file_hash(PREPARED[0])==PREPARED[1]
    with STOCK.open('rb') as f, mmap.mmap(f.fileno(),length=524288*512,
                                          offset=2048*512,access=mmap.ACCESS_COPY) as data:
        apply(data,PREPARED[0])
        count=fat32_inventory(data,2048)['data_clusters']
        assert count==512000
        baseline=allocated(data,count)
        apply(data,cut)
        before=fat32_inventory(data,2048)
        try:
            prior=orphan_sets(data,count)
        except ValueError:
            prior=None
        apply(data,folder/'writes.bin')
        after=fat32_inventory(data,2048)
        stats=allocation_stats(data,count)
        orphans=orphan_sets(data,count)
        assert len(orphans)==stats['unowned']+stats['bad']
        clean=not orphans and after['fats_equal']
        return dict(cut=n,cut_hash=seeds[1][1],before_diff=before['fat_entries_different'],
                    before_unowned_first_fat=len(prior) if prior is not None else None,
                    oem_completed=installer_stage_passed('applied',report),after_diff=after['fat_entries_different'],
                    stats=stats,unowned_held_before_install=len(orphans&baseline),
                    retained_orphans=len(prior&orphans) if prior is not None else None,
                    unowned_range=[min(orphans),max(orphans)] if orphans else None,
                    volume=sha256(data).hexdigest(),allocation_gate=clean,trace=replay)


if __name__=='__main__':
    print(json.dumps(inspect_cut(int(sys.argv[1]))))
