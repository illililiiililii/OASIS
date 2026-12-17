"""Audit both FAT32 views of a PC OEM APP update without materializing DiskA."""

import argparse
from io import BytesIO
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack_from
from typing import NamedTuple

from pyfatfs.PyFatFS import PyFatBytesIOFS

from build_gd13my_app_archive import ARCHIVE_NAMES
from build_gd13my_diska import app_files
from verify_gd13my_oem_media import (AppPartitionOverlay, DISK_START_LBA, disk_partition_ranges,
                                     read_update_journal)


# These exact .061 PC packages omit one OEM resource. No arbitrary extra
# on-disk member is allowed, including in other 122-entry packages.
RETAINED_RB = '/application/av/rbmedia_lit.gcf'
RETAINED_SHA = '4db258c8210b30def00df799cb722d57e0116ae21a4ebb0674507faf5dee5496'
A002_PAIR = ('f3df501a031e93ebde353edd872cd3a61ba92411ab97f9014b9988a6e375000c',
             '89ecd4c527cb4027597e9d2e37a283c887835efc2157c1ba1dac37873278d7bc')
A003_PAIR = ('49ab566ff9a343473adb1c85b0707b64e4608fe0fd4e3697d41311adcf49ed69',
             '6e639a2e8f5972c6de49fc5f053152d73751eaff004ea0a8d4f1ad71b717b759')


def retained_member(pair, expected, names, fs):
    if pair not in (A002_PAIR, A003_PAIR):
        return
    if len(expected) != 122 or names.keys() - expected.keys() != {RETAINED_RB}:
        raise ValueError('Expected one retained .061 resource')
    path = names[RETAINED_RB]
    if fs.getsize(path) != 78216449:
        raise ValueError('Unexpected retained size')
    data = fs.readbytes(path)
    if sha256(data).hexdigest() != RETAINED_SHA:
        raise ValueError('Unexpected retained content')
    expected[RETAINED_RB] = data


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


def reachable_clusters(volume, data_clusters):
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
    return owned


def allocation_stats(volume, data_clusters):
    """Account for every data cluster, including allocated but unreachable chains."""
    sector, spc, reserved, copies = unpack_from('<HBHB', volume, 11)
    fat_bytes = sector * unpack_from('<I', volume, 36)[0]
    first = sector * reserved
    if (copies != 2 or not sector or not spc or not reserved or data_clusters <= 0 or
            (data_clusters + 2)*4 > fat_bytes or
            first + copies*fat_bytes + data_clusters*sector*spc != len(volume)):
        raise ValueError('Invalid FAT geometry for ownership check')
    view = memoryview(volume)
    if view[first:first+fat_bytes] != view[first+fat_bytes:first+2*fat_bytes]:
        raise ValueError('FAT disagreement')
    owned = reachable_clusters(volume, data_clusters)
    unowned = unusable = 0
    for cluster in range(2, data_clusters+2):
        if owned[cluster]:
            continue
        value = unpack_from('<I', volume, first+4*cluster)[0] & 0x0fffffff
        if value == 0x0ffffff7:
            unusable += 1
        elif value:
            unowned += 1
    return dict(owned=sum(owned), unowned=unowned, bad=unusable)


def verify_diska_metadata(volume):
    """Reject noncanonical .061 metadata, even if both copies agree."""
    if len(volume) != 524288*512:
        raise ValueError('Unexpected DiskA size')
    meta = fat32_inventory(volume, 2048)
    if (not meta['fats_equal'] or meta['data_clusters'] != 512000 or
            unpack_from('<HBB', volume, 14) != (3072, 2, 0) or volume[21] != 0xf8 or
            unpack_from('<IIIIHH', volume, 32) != (524288, 4608, 0, 2, 1, 6)):
        raise ValueError('Unexpected DiskA layout or mirror disagreement')
    if volume[:512] != volume[3072:3584]:
        raise ValueError('DiskA backup boot sector mismatch')
    for sector in (1, 7):
        start = sector * 512
        sig, free, nxt = unpack_from('<III', volume, start+484)
        if (volume[start:start+4] != b'RRaA' or sig != 0x61417272 or
                unpack_from('<I',volume,start+508)[0] != 0xaa550000 or
                (free != 0xffffffff and free > 512000) or
                (nxt != 0xffffffff and not 2 <= nxt < 512002)):
            raise ValueError(f'DiskA invalid FSInfo at {sector}')
    first, second = unpack_from('<II',volume,3072*512)
    if first & 0xfffffff != 0xffffff8 or second & 0xfffffff != 0xfffffff:
        raise ValueError(f'DiskA reserved FAT entries {first:08x} {second:08x}')


def verify_raw_chains(volume, data_clusters):
    verify_diska_metadata(volume)
    return verify_chain_accounting(volume, data_clusters)


def verify_chain_accounting(volume, data_clusters):
    stats = allocation_stats(volume, data_clusters)
    if stats['unowned'] or stats['bad']:
        raise ValueError(f"DiskA has {stats['unowned']} unowned and {stats['bad']} bad clusters")
    return stats['owned']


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


class DiskASnapshot(NamedTuple):
    """Only these immutable bytes are bound. No path authorizes later use."""
    volume: bytes
    payloads: tuple[bytes, ...]
    binding_sha256: str


def file_sha256(path):
    digest = sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def bound_snapshot(media, disk, archive, journals, binding_sha256):
    """Re-audit a previously pinned, contiguous and marker-free offline APP."""
    if not isinstance(binding_sha256, str) or len(binding_sha256) != 64:
        raise ValueError('A pinned SHA-256 is required')
    return _audit(media, disk, archive, journals, False, False, True, binding_sha256)


def audit(media, disk, archive, journals, marker=False, *, diagnose=False, check_av=False):
    return _audit(media, disk, archive, journals, marker, diagnose, check_av, None)


def _audit(media, disk, archive, journals, marker, diagnose, check_av, pin):
    journals = tuple(journals)
    archives = [archive / name for name in ARCHIVE_NAMES]
    payloads = tuple(path.read_bytes() for path in archives)
    members = list(app_files(*payloads))
    expected = {path.casefold(): data for path, data in members}
    if len(members) != len(expected):
        raise ValueError('APP archive contains conflicting path case')
    sources = [media, disk, *journals, *archives]

    def stamps():
        return [(s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
                for s in (p.stat() for p in sources)]
    before = stamps()
    with media.open('rb') as full, disk.open('rb') as app:
        mbr, disk_mbr = full.read(512), app.read(512)
        if len(mbr) != 512 or len(disk_mbr) != 512:
            raise ValueError('Short MBR read')
        parts = disk_partition_ranges(mbr)
        start, end = next(part['lba'] for part in parts if part['index'] == 0)
        backing = AppPartitionOverlay(full, app)
        offset = (start - DISK_START_LBA) * 512
        backing.seek(offset)
        volume = bytearray(backing.read((end - start + 1) * 512))
    if len(volume) != (end - start + 1) * 512:
        raise ValueError('Short DiskA read')
    base_hash = sha256(volume).hexdigest()
    journal_hashes = []
    for path in journals:
        # read_update_journal requires strictly increasing, unique 516-byte records.
        journal_hash = sha256()
        for lba, data in read_update_journal(path, parts).items():
            journal_hash.update(pack('<I', lba))
            journal_hash.update(data)
            if start <= lba <= end:
                index = (lba - start) * 512
                volume[index:index + 512] = data
        journal_hashes.append(journal_hash.hexdigest())

    binding = dict(scope='GD13MY-PC-DiskA-v1', media_mbr=sha256(mbr).hexdigest(),
                   disk_mbr=sha256(disk_mbr).hexdigest(), base=base_hash,
                   journals=journal_hashes, effective=sha256(volume).hexdigest(),
                   archive={n: sha256(p).hexdigest() for n, p in zip(ARCHIVE_NAMES, payloads)})
    digest = sha256(json.dumps(binding, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if pin is not None and digest != pin:
        raise ValueError('DiskA audit binding changed')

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
        pair = tuple(binding['archive'].values())
        retained_member(pair, expected, names, fs)
        if pair in (A002_PAIR, A003_PAIR):
            check_av = True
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
        if full.read(512) != mbr or app.read(512) != disk_mbr:
            raise ValueError('MBR changed after snapshot')
        backing = AppPartitionOverlay(full, app)
        backing.seek((start - DISK_START_LBA)*512)
        fresh = sha256()
        remaining = len(volume)
        while remaining:
            data = backing.read(min(remaining, 1024*1024))
            if not data or len(data)>remaining:
                raise ValueError('Short or invalid DiskA reread')
            fresh.update(data)
            remaining -= len(data)
        if fresh.hexdigest() != base_hash:
            raise ValueError('DiskA changed after snapshot')
    if ([file_sha256(p) for p in journals] != journal_hashes or
            [file_sha256(p) for p in archives] != list(binding['archive'].values())):
        raise ValueError('APP archive or journal changed after snapshot')
    if before != stamps():
        raise ValueError('Input changed during DiskA audit')
    if pin is not None:
        if not inventory['av_layout']['contiguous']:
            raise ValueError('Cannot bind a fragmented AV layout')
        return DiskASnapshot(bytes(volume), payloads, digest)
    return {**inventory, 'binding': binding, 'binding_sha256': digest,
            'app_members': len(expected), 'fat_views_verified': 2,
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
