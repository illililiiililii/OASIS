"""Audit both FAT32 views of a PC OEM APP update without materializing DiskA."""

import argparse
from io import BytesIO
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from pyfatfs.PyFatFS import PyFatBytesIOFS

from build_gd13my_app_archive import ARCHIVE_NAMES
from build_gd13my_diska import app_files
from verify_gd13my_oem_media import (AppPartitionOverlay, DISK_START_LBA, disk_partition_ranges,
                                     read_update_journal)


def fat32_inventory(volume, partition_lba):
    """Describe the mirrored FAT32 bench layout before any directory traversal."""
    sector_size, cluster, reserved, copies = unpack_from('<HBHB', volume, 11)
    total, fat_sectors, flags, version, root = unpack_from('<IIHHI', volume, 32)
    if (sector_size != 512 or copies != 2 or not reserved or not fat_sectors
            or not cluster or cluster & (cluster - 1) or flags or version
            or total * sector_size != len(volume) or volume[17:21] != bytes(4)
            or volume[22:24] != bytes(2) or volume[510:512] != b'\x55\xaa'):
        raise ValueError('Expected the mirrored FAT32 DiskA bench profile')
    clusters = (total - reserved - copies * fat_sectors) // cluster
    if not 65525 <= clusters <= fat_sectors * 128 - 2 or not 2 <= root < clusters + 2:
        raise ValueError('Invalid DiskA FAT32 capacity or root cluster')
    fat = memoryview(volume)[reserved * 512:(reserved + copies * fat_sectors) * 512]
    size = fat_sectors * 512
    differences = []
    if fat[:size] != fat[size:]:
        for pos in range(0, size, 512):
            if fat[pos:pos + 512] != fat[size + pos:size + pos + 512]:
                differences.extend(pos // 4 + i for i, (a, b) in enumerate(zip(
                    unpack_from('<128I', fat, pos), unpack_from('<128I', fat, size + pos))) if a != b)
    first = partition_lba + reserved
    return {'data_clusters': clusters, 'fats_equal': not differences, 'fat_entries_different': len(differences),
            'fat_copy_lbas': [first, first + fat_sectors],
            'first_last_different_entries': [differences[0], differences[-1]] if differences else [],
            'first_copy_different_lbas': sorted({first + i // 128 for i in differences})}


def verify_raw_chains(volume, data_clusters):
    """Bound every chain before PyFatFS sees a possibly cyclic directory."""
    sector, spc, reserved, copies = unpack_from('<HBHB', volume, 11)
    fat_sectors, root = unpack_from('<I4xI', volume, 36)
    size = sector * spc
    base = sector * (reserved + copies * fat_sectors)
    owned = bytearray(data_clusters + 2)
    pending = [(root, None, 0)]
    while pending:
        head, expected, depth = pending.pop()
        if depth > 64:
            raise ValueError('DiskA directory nesting exceeds bench limit')
        count = 0
        scan = expected is None
        c = head
        while True:
            if not 2 <= c < len(owned) or owned[c]:
                raise ValueError(f'Invalid, shared or cyclic raw DiskA cluster {c}')
            owned[c] = 1
            count += 1
            if scan:
                pos = base + (c-2) * size
                for off in range(pos, pos+size, 32):
                    if volume[off] == 0:
                        scan = False
                        break
                    attr = volume[off+11]
                    if volume[off] == 0xe5 or attr == 15 or attr & 8:
                        continue
                    if volume[off:off+11] in (b'.          ', b'..         '):
                        continue
                    high, low, length = unpack_from('<H4xHI', volume, off+20)
                    first = (high << 16) | low
                    if not (attr & 16) and not length and not first:
                        continue
                    need = None if attr & 16 else (length+size-1)//size
                    pending.append((first, need, depth+1))
            nxt = unpack_from('<I', volume, reserved*sector+4*c)[0] & 0x0fffffff
            if nxt >= 0x0ffffff8:
                break
            if nxt >= 0x0ffffff0:
                raise ValueError('Reserved or bad DiskA cluster')
            c = nxt
        if expected is not None and count != expected:
            raise ValueError(f'DiskA length mismatch at {head}: need {expected}, found {count}')
    return sum(owned)


def verify_allocation(fs, paths, data_clusters):
    """Check ownership even if a host-side marker operation made both tables identical."""
    owned = bytearray(data_clusters + 2)
    for path in ['/', *fs.walk.dirs('/'), *paths]:
        entry = fs.fs.root_dir if path == '/' else fs._get_dir_entry(path)
        first = entry.get_cluster()
        if not first and not entry.filesize and not entry.is_directory():
            continue
        for cluster in fs.fs.get_cluster_chain(first):
            if not 2 <= cluster < len(owned) or owned[cluster]:
                raise ValueError(f'Invalid, shared or cyclic DiskA cluster {cluster} at {path}')
            owned[cluster] = 1
    unowned = sum(1 for i in range(2, len(owned)) if not owned[i] and fs.fs.fat[i] & 0x0fffffff)
    if unowned:
        raise ValueError(f'DiskA has {unowned} unowned or unusable clusters')
    return sum(owned)


def av_layout(chain):
    previous = None
    clusters = breaks = 0
    for cluster in chain:
        clusters += 1
        if previous is not None and cluster != previous + 1:
            breaks += 1
        previous = cluster
    if not clusters:
        raise ValueError('Empty AV resource chain')
    return dict(clusters=clusters, breaks=breaks, contiguous=not breaks)


def audit(media, disk, archive, journals, marker=False, *, diagnose=False, check_av=False):
    sources = [media, disk, *journals, *(archive / n for n in ARCHIVE_NAMES)]
    def stamps():
        return [(s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
                for s in (p.stat() for p in sources)]
    before = stamps()
    members = list(app_files(*((archive / name).read_bytes() for name in ARCHIVE_NAMES)))
    expected = {path.casefold(): data for path, data in members}
    if len(members) != len(expected):
        raise ValueError('APP archive contains conflicting path case')
    with media.open('rb') as full, disk.open('rb') as app:
        parts = disk_partition_ranges(full.read(512))
        start, end = next(part['lba'] for part in parts if part['index'] == 0)
        backing = AppPartitionOverlay(full, app)
        offset = (start - DISK_START_LBA) * 512
        backing.seek(offset)
        volume = bytearray(backing.read((end - start + 1) * 512))
    base_hash = sha256(volume).digest()
    for path in journals:
        for lba, data in read_update_journal(path, parts).items():
            if start <= lba <= end:
                index = (lba - start) * 512
                volume[index:index + 512] = data

    inventory = fat32_inventory(volume, start - DISK_START_LBA)
    if not inventory['fats_equal']:
        if diagnose:
            return {**inventory, 'app_members': None, 'fat_views_verified': 0, 'journal_count': len(journals)}
        raise ValueError(f'DiskA FAT32 mirrors disagree: {inventory}')
    # Both tables are byte-identical. Read one view without changing either copy.
    raw_count = verify_raw_chains(volume, inventory['data_clusters'])
    with PyFatBytesIOFS(BytesIO(volume)) as fs:
        paths = list(fs.walk.files('/'))
        inventory['owned_clusters'] = verify_allocation(fs, paths, inventory['data_clusters'])
        if raw_count != inventory['owned_clusters']:
            raise ValueError('Raw and filesystem DiskA ownership differ')
        names = {path.casefold(): path for path in paths}
        install = names.pop('/install.a', None)
        if bool(install) != marker or (install and fs.getsize(install) != 1):
            raise ValueError('Unexpected OEM install marker')
        if len(names) + int(marker) != len(paths) or names.keys() != expected.keys():
            raise ValueError('Unexpected files on DiskA')
        if check_av:
            resource = names.get('/application/av/rbmedia_lit.gcf')
            if not resource:
                raise ValueError('Missing .061 AV resource')
            first = fs._get_dir_entry(resource).get_cluster()
            inventory['av_layout'] = av_layout(fs.fs.get_cluster_chain(first))
        for key, path in names.items():
            if fs.readbytes(path) != expected[key]:
                raise ValueError(f'DiskA has a changed APP member: {path}')
    # A second, independently opened view catches a changing backing image
    # even where file size and timestamps have not changed.
    with media.open('rb') as full, disk.open('rb') as app:
        backing = AppPartitionOverlay(full,app)
        backing.seek((start - DISK_START_LBA)*512)
        fresh = sha256()
        remaining = len(volume)
        while remaining:
            data = backing.read(min(remaining, 1024*1024))
            if not data or len(data)>remaining:
                raise ValueError('Short or invalid DiskA reread')
            fresh.update(data)
            remaining -= len(data)
        if fresh.digest() != base_hash:
            raise ValueError('DiskA changed after snapshot')
    if before != stamps():
        raise ValueError('Input changed during DiskA audit')
    return {**inventory, 'app_members': len(expected), 'fat_views_verified': 2,
            'install_marker': marker, 'journal_count': len(journals)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('media', type=Path)
    parser.add_argument('disk', type=Path)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--journal', type=Path, action='append', default=[])
    parser.add_argument('--marker', action='store_true', help='Expect the one-byte prepared install marker')
    parser.add_argument('--diagnose', action='store_true',
                        help='On a mismatch print FAT diagnostics, skip traversal and still exit nonzero')
    parser.add_argument('--require-contiguous-av', action='store_true',
                        help='Reject fragmented .061 RBMedia on FAT32. No camera safety guarantee.')
    args = parser.parse_args()
    report = audit(args.media, args.disk, args.archive, args.journal, args.marker, diagnose=args.diagnose,
                   check_av=args.require_contiguous_av)
    print(json.dumps(report))
    if not report['fats_equal']:
        raise SystemExit(1)
    if args.require_contiguous_av and not report['av_layout']['contiguous']:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
