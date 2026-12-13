"""Read a closed GD13MY bench journal, rejecting inconsistent DiskA3 telemetry."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
from struct import unpack_from

from audit_gd13my_oem_app import DISK_START_LBA, fat32_inventory
from verify_gd13my_rc3_storage import decode_name

DIAG = '/i30-aa-diagnostics.log'
GPS = '/drfish/ergpsres.log'
ROW = re.compile(rb'[0-9]{1,10} [a-zA-Z0-9_]{1,40} [0-9]{1,10} [0-9]{1,10}\n')
GPS_HEADER = b'[GPS Reset]'


def snapshot(media, journal):
    """Only use copies of closed journals. Do not mix the two disk LBA bases."""
    journal = journal.resolve(strict=True)
    if any(Path(str(journal) + suffix).exists() for suffix in ('-journal', '-wal', '-shm')):
        raise ValueError('Supply a closed standalone SQLite copy')
    with media.open('rb') as disk:
        mbr = disk.read(512)
        if mbr[510:] != b'\x55\xaa' or mbr[482] != 12:
            raise ValueError('Missing DiskA3 FAT32 partition')
        first, count = unpack_from('<II', mbr, 486)
        if not first or count != 131072:
            raise ValueError('Expected a 64 MiB DiskA3')
        disk.seek(first * 512)
        volume = bytearray(disk.read(count * 512))
        if len(volume) != count * 512:
            raise ValueError('Truncated DiskA3')
    start = first + DISK_START_LBA
    digest = sha256(mbr[478:494])
    digest.update(volume)
    identity = f'{start}:{count}:{digest.hexdigest()}'
    source_hash = sha256(journal.read_bytes()).hexdigest()
    with closing(sqlite3.connect(journal.as_uri() + '?mode=ro&immutable=1', uri=True)) as db:
        if db.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
            raise ValueError('Invalid SQLite snapshot')
        if not db.execute('SELECT 1 FROM disk WHERE identity=?', (identity,)).fetchone():
            raise ValueError('DiskA3 image identity mismatch')
        saved = set()
        for lba, data in db.execute('SELECT lba,data FROM sectors WHERE lba>=? AND lba<?',
                                    (start, start + count)):
            if type(lba) is not int or lba in saved or not isinstance(data, bytes) or len(data) != 512:
                raise ValueError('Malformed DiskA3 sector')
            saved.add(lba)
            index = (lba - start) * 512
            volume[index:index+512] = data
    if source_hash != sha256(journal.read_bytes()).hexdigest():
        raise ValueError('Journal changed during audit')
    return volume, start, {'identity': identity, 'saved_sectors': len(saved),
                           'journal_sha256': source_hash}


def walk(volume, fat, data_sector, limit, root):
    """Bound all chains and account for slack without interpreting it as file data."""
    owners = bytearray(limit)
    files = {}
    names = set()
    pending = [('', root)]

    def claim(first):
        chain = []
        while True:
            if not 2 <= first < limit or owners[first]:
                raise ValueError(f'Invalid, shared or cyclic cluster {first}')
            owners[first] = 1
            chain.append(first)
            first = unpack_from('<I', fat, first * 4)[0] & 0x0fffffff
            if first >= 0x0ffffff8:
                return chain

    def sector(n):
        offset = (data_sector + n - 2) * 512
        return volume[offset:offset+512]

    while pending:
        parent, first = pending.pop()
        fragments = []
        for n in claim(first):
            block = sector(n)
            for pos in range(0, 512, 32):
                record = block[pos:pos+32]
                if not record[0]:
                    break
                if record[0] == 0xe5:
                    fragments.clear()
                    continue
                if record[11] == 15:
                    if len(fragments) >= 20:
                        raise ValueError('Oversized FAT name')
                    fragments.append(record)
                    continue
                alias = bytes(record[:11])
                if record[11] & 8 or alias in (b'.          ', b'..         '):
                    fragments.clear()
                    continue
                name = decode_name(alias, fragments).casefold()
                fragments.clear()
                path = parent + '/' + name
                if not name or name in ('.', '..') or '/' in name or '\\' in name or path in names:
                    raise ValueError('Ambiguous DiskA3 name')
                names.add(path)
                cluster = unpack_from('<H', record, 20)[0] << 16 | unpack_from('<H', record, 26)[0]
                if record[11] & 16:
                    pending.append((path, cluster))
                    continue
                size = unpack_from('<I', record, 28)[0]
                chain = claim(cluster) if cluster else []
                if size > len(chain) * 512:
                    raise ValueError('File size exceeds chain')
                files[path] = (size, chain)
            else:
                continue
            break
        if fragments:
            raise ValueError('Dangling FAT fragments')
    unowned = sum(not owners[i] and bool(unpack_from('<I', fat, 4*i)[0] & 0x0fffffff)
                  for i in range(2, limit))
    if unowned:
        raise ValueError(f'{unowned} unowned or unusable clusters')
    if DIAG not in files:
        raise ValueError('Missing diagnostic file')
    size, chain = files[DIAG]
    if max(size, len(chain) * 512) > 131072:
        raise ValueError('Oversized diagnostic file or allocation')
    data = b''.join(sector(n) for n in chain)[:size]
    end = events = 0
    while match := ROW.match(data, end):
        tick, _, a, b = match.group().split()
        if max(int(tick), int(a), int(b)) > 0xffffffff:
            break
        end = match.end()
        events += 1
    gps_size, gps_chain = files.get(GPS, (None, []))
    excess = sum(len(ids) > (length + 511) // 512 for length, ids in files.values())
    return {'files': len(files), 'owned_clusters': sum(owners), 'unowned_clusters': unowned,
            'overallocated_files': excess, 'diagnostic_bytes': size, 'diagnostic_chain': chain,
            'diagnostic_sha256': sha256(data).hexdigest(), 'prefix_bytes': end, 'prefix_rows': events,
            'first_nul': data.find(b'\0'), 'first_gps_header': data.find(GPS_HEADER),
            'diagnostic_allocation_with_gps_header': [n for n in chain if sector(n).startswith(GPS_HEADER)],
            'gps_bytes': gps_size, 'gps_chain': gps_chain[:8], 'gps_cluster_count': len(gps_chain),
            'log_structurally_valid': bool(size and end == size and not excess)}


def audit(media, journal):
    volume, start, result = snapshot(media, journal)
    info = fat32_inventory(volume, start)
    result.update(info)
    if not info['fats_equal'] or volume[13] != 1:
        raise ValueError('Expected identical FAT32 tables and single-sector clusters')
    a, b = (lba - start for lba in info['fat_copy_lbas'])
    fat = memoryview(volume)[a*512:b*512]
    if (unpack_from('<I', fat, 0)[0] & 0x0fffffff) != 0x0ffffff8:
        raise ValueError('Invalid FAT32 reserved entry')
    root = unpack_from('<I', volume, 44)[0]
    result.update(walk(volume, fat, 2*b-a, info['data_clusters']+2, root))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('media', type=Path)
    parser.add_argument('journal', type=Path)
    args = parser.parse_args()
    try:
        report = audit(args.media, args.journal)
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, sort_keys=True, indent=2))
    raise SystemExit(0 if report['log_structurally_valid'] else 1)
