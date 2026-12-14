"""Offline .061 FAT32 layout history. A sorted final-sector journal is not a write timeline."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from audit_gd13my_oem_app import (PyFatBytesIOFS, av_layout, fat32_inventory,
                                  verify_raw_chains, verify_allocation, app_files, ARCHIVE_NAMES)
from verify_gd13my_oem_media import DISK_START_LBA, disk_partition_ranges, iter_partition_journal


def snapshot(volume, label, official, candidate):
    meta = fat32_inventory(volume, 2048)
    if not meta['fats_equal']:
        raise ValueError('FAT disagreement')
    big = {}
    changed = []
    raw = verify_raw_chains(volume,meta['data_clusters'])
    with PyFatBytesIOFS(BytesIO(volume)) as fs:
        paths = list(fs.walk.files('/'))
        owned = verify_allocation(fs, paths, meta['data_clusters'])
        if owned != raw:
            raise ValueError('Different raw and filesystem cluster counts')
        names = {p.casefold() for p in paths}
        expected = candidate if label=='apply' else official
        if len(names)!=len(paths) or names!=expected.keys() or '/install.a' in names:
            raise ValueError('Incomplete APP or marker still present')
        for path in paths:
            p = path.casefold()
            entry = fs._get_dir_entry(path)
            digest = sha256(fs.readbytes(path)).digest()
            if expected[p]!=digest:
                raise ValueError('APP content mismatch '+p)
            if digest != official.get(p):
                changed.append(p)
            if entry.filesize >= 1024*1024:
                chain = list(fs.fs.get_cluster_chain(entry.get_cluster()))
                if len(chain)*512 != (entry.filesize+511)//512*512:
                    raise ValueError('Wrong chain length')
                big[p] = dict(**av_layout(chain), first=chain[0], last=chain[-1],
                              transitions=[b for a,b in zip(chain,chain[1:]) if b!=a+1])
    if (label=='initial' or 'rollback' in label or label.startswith('chain')) and changed:
        raise ValueError('Not the official image')
    return dict(stage=label,members=len(paths),owned=owned,differing=len(changed),
                resources=big,volume_sha256=sha256(volume).hexdigest())


def history(disk, archive, root, repeats):
    candidate = {p.casefold():sha256(data).digest() for p,data in
                 app_files(*[(root.parent/'archive'/n).read_bytes() for n in ARCHIVE_NAMES])}
    if len(candidate)!=123:
        raise ValueError('Need 123 candidate files')
    official = {p.casefold():sha256(data).digest() for p,data in
                app_files(*[(archive/n).read_bytes() for n in ARCHIVE_NAMES])}
    if len(official)!=119:
        raise ValueError('Need the original 119-member archive')
    data = disk.read_bytes()
    first,last = disk_partition_ranges(data[:512])[0]['lba']
    if first!=DISK_START_LBA+2048 or last-first!=524287:
        raise ValueError('Wrong bench geometry')
    volume = bytearray(data[2048*512:])
    yield snapshot(volume,'initial',official,candidate)
    phases=['fresh-prepare','apply']
    if not repeats:
        phases.append('cold-candidate')
    phases.extend(['rollback-prepare','rollback-apply'])
    if repeats:
        for i in range(2,6):
            phases.extend([f'cold-chain{i-1}', f'chain{i}-prepare', f'chain{i}-apply'])
    for name in phases:
        journal=root/name/'writes.bin'
        for sector,raw in iter_partition_journal(journal,first,0xffffffff):
            if sector<=last:
                at=(sector-first)*512
                volume[at:at+512]=raw
        if name.endswith('apply'):
            yield snapshot(volume,name,official,candidate)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('disk','official','root'):
        p.add_argument(key,type=Path)
    p.add_argument('--chain',action='store_true')
    a=p.parse_args()
    for row in history(a.disk,a.official,a.root,a.chain):
        print(json.dumps(row),flush=True)
