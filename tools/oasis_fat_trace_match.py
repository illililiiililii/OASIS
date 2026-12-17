"""Compare a recorded virtual FAT-sector run with one read-only FAT32 file chain.

This is an address-range correlation, not a trace of the requesting file handle.
File contents are not read, and the image is opened read-only.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct


def inspect_chain(table, head, file_size, cluster_bytes, max_clusters):
    needed = (file_size + cluster_bytes - 1) // cluster_bytes
    if not needed or needed > max_clusters or len(table) < max_clusters * 4:
        raise ValueError('invalid file size or FAT geometry')
    seen, chain = set(), []
    current = head
    for _ in range(needed):
        if current < 2 or current >= max_clusters or current in seen:
            raise ValueError('out-of-range or cyclic chain')
        seen.add(current)
        chain.append(current)
        following = struct.unpack_from('<I', table, current * 4)[0] & 0x0fffffff
        current = following
    if current < 0x0ffffff8:
        raise ValueError('chain exceeds declared file size or has invalid EOC')
    return chain, current


def match(image, probe, summary, path):
    from pyfatfs.PyFatFS import PyFatFS

    document = json.loads(probe.read_text(encoding='utf8'))
    result = json.loads(summary.read_text(encoding='utf8-sig'))
    if image.stat().st_size != document['input']['disk_size']:
        raise ValueError('image size differs from observed run')
    geom = next(g for g in result['geometry'] if g['index'] == 2)
    partition = next(p for p in next(e['data'] for e in document['events']
                                     if e['event'] == 'mmc-read-trace')['partitions']['entries']
                     if p['index'] == 2)
    with image.open('rb') as file:
        mbr = file.read(512)
        if sha256(mbr).hexdigest() != result['mbr_sha256']:
            raise ValueError('MBR differs from observed run')
        file.seek(geom['start'] * 512)
        boot = file.read(512)
        if sha256(boot).hexdigest() != geom['boot_sector_sha256']:
            raise ValueError('partition boot sector differs from observed run')
        file.seek((geom['start'] + geom['reserved']) * 512)
        fat = file.read(geom['fat_sectors_each'] * 512)
        mirror = file.read(geom['fat_sectors_each'] * 512)
    if len(fat) != geom['fat_sectors_each'] * 512 or fat != mirror:
        raise ValueError('FAT copies differ or are truncated')
    with PyFatFS(str(image), read_only=True, offset=geom['start'] * 512) as fs:
        entry = fs._get_dir_entry(path)
        size, head = entry.filesize, entry.get_cluster()
    data_sectors = (partition['sectors'] - geom['reserved'] -
                    geom['fats'] * geom['fat_sectors_each'])
    cluster_limit = min(len(fat) // 4, data_sectors // geom['sectors_per_cluster'] + 2)
    chain, eoc = inspect_chain(fat, head, size, geom['sectors_per_cluster'] * 512, cluster_limit)
    transitions = sum(b != a + 1 for a, b in zip(chain, chain[1:]))
    fat_start = geom['start'] + geom['reserved']
    first, last = fat_start + min(chain) // 128, fat_start + max(chain) // 128
    run = result['groups']['navi-step1-start..navi-step1-end']['fat_single_sector_runs']['partition-2-fat']
    return {'scope': 'read-only FAT chain and LBA-range correlation; not file-handle attribution',
            'path': path, 'file_size': size, 'first_cluster': head, 'last_cluster': chain[-1],
            'clusters': len(chain), 'nonconsecutive_transitions': transitions, 'eoc': hex(eoc),
            'fat_sha256': sha256(fat).hexdigest(), 'fat_copies_equal': True,
            'file_fat_sector_min': first, 'file_fat_sector_max': last,
            'observed_filtered_run': run,
            'range_equals_observed': (first, last) == (run['first_image_lba'], run['last_image_lba']),
            'data_content_read': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('probe', type=Path)
    parser.add_argument('summary', type=Path)
    parser.add_argument('--file', default='/Map/map/HM_LE_3d.hafp')
    args = parser.parse_args()
    print(json.dumps(match(args.image, args.probe, args.summary, args.file), indent=2))
