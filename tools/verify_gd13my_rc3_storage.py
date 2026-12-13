"""Read-only APP, FAT and write audit of a six-stage no-format PC run."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from build_gd13my_app_archive import ARCHIVE_HASHES, ARCHIVE_NAMES
from build_gd13my_diska import app_files
from verify_gd13my_rc28_geometry import (CONTROL, STAGES, disk_partition_ranges, layout,
                                         replay, validate_stage)

# Pinned compact PC control only. Never interpret these as hardware offsets.
FIRST_FAT = 5120
FAT_BYTES = 4608 * 512
DATA = FAT_BYTES * 2
LIMIT = 512000 + 2
RC2_EVIDENCE = 'fe54eb22f6ec39dbb5753e38272160953abfd1d29e0df4ca786f2eee1e7c8e22'


def expected_files(folder, hashes, count):
    blobs = [(folder / name).read_bytes() for name in ARCHIVE_NAMES]
    if tuple(sha256(blob).hexdigest() for blob in blobs) != tuple(hashes):
        raise ValueError(f'Unexpected APP header or payload in {folder}')
    files = {}
    for path, data in app_files(*blobs):
        key = path.casefold()
        if key in files:
            raise ValueError(f'Duplicate APP path {key}')
        files[key] = sha256(data).hexdigest()
    if len(files) != count:
        raise ValueError(f'Expected {count} APP files')
    return files


def decode_name(short, fragments):
    if not fragments:
        suffix = short[8:].rstrip()
        return (short[:8].rstrip() + (b'.' + suffix if suffix else b'')).decode('ascii')
    checksum = 0
    for byte in short:
        checksum = (((checksum & 1) << 7) + (checksum >> 1) + byte) & 255
    chunks = []
    for index, record in enumerate(reversed(fragments), 1):
        ordinal = index | (0x40 if index == len(fragments) else 0)
        if record[0] != ordinal or record[13] != checksum:
            raise ValueError('Invalid FAT long name sequence or alias checksum')
        chunks.append(record[1:11] + record[14:26] + record[28:32])
    return b''.join(chunks).decode('utf-16le').split(chr(0))[0]


def inventory(image):
    """Check mirrored raw FATs, then walk their common snapshot with bounded ownership."""
    if len(image) != DATA + (LIMIT - 2) * 512:
        raise ValueError('Unexpected PC DiskA extent')
    info = layout(image)  # Byte equality is mandatory before following any chain.
    fat = memoryview(image)[:FAT_BYTES]
    if fat[:8] != bytes.fromhex('f8ffff0fffffff0f') or any(fat[LIMIT * 4:]):
        raise ValueError('Unexpected reserved FAT entries or nonzero allocation padding')
    owners = bytearray(LIMIT)
    files = {}
    dirs = set()
    pending = [('', 2)]

    def chain(cluster):
        while True:
            if not 2 <= cluster < LIMIT or owners[cluster]:
                raise ValueError(f'Out of range, cyclic or shared cluster {cluster}')
            owners[cluster] = 1
            offset = DATA + (cluster - 2) * 512
            yield image[offset:offset + 512]
            cluster = unpack_from('<I', fat, 4 * cluster)[0] & 0x0fffffff
            if cluster >= 0x0ffffff8:
                return

    while pending:
        parent, directory = pending.pop()
        fragments = []
        ended = False
        for block in chain(directory):
            if ended:
                continue  # Continue accounting for allocated directory slack.
            for pos in range(0, 512, 32):
                record = block[pos:pos + 32]
                if not record[0]:
                    ended = True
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
                name = decode_name(alias, fragments)
                fragments.clear()
                if not name or name in ('.', '..') or '/' in name or chr(92) in name:
                    raise ValueError('Invalid FAT name')
                path = parent + '/' + name.casefold()
                if path in files or path in dirs:
                    raise ValueError(f'Duplicate FAT path {path}')
                first = unpack_from('<H', record, 20)[0] << 16 | unpack_from('<H', record, 26)[0]
                if record[11] & 16:
                    dirs.add(path)
                    pending.append((path, first))
                    continue
                remaining = unpack_from('<I', record, 28)[0]
                digest = sha256()
                if first:
                    for sector in chain(first):
                        if not remaining:
                            raise ValueError(f'Excess allocated clusters for {path}')
                        digest.update(sector[:remaining])
                        remaining -= min(512, remaining)
                if remaining:
                    raise ValueError(f'Truncated file {path}')
                files[path] = digest.hexdigest()
        if fragments:
            raise ValueError('Dangling long-name entry')
    orphaned = sum(1 for i in range(2, LIMIT)
                   if not owners[i] and unpack_from('<I', fat, 4 * i)[0] & 0x0fffffff)
    if orphaned:
        raise ValueError(f'{orphaned} unowned or unusable clusters')
    info.update(owned_clusters=sum(owners), unowned_clusters=orphaned, fat_views_verified=2,
                directories=len(dirs) + 1)
    return info, files, dirs


def check_image(image, expected, dirs, marker):
    info, files, actual_dirs = inventory(image)
    observed = files.pop('/install.a', None)
    if observed != (sha256(bytes([1])).hexdigest() if marker else None):
        raise ValueError('Missing, stale or incorrect installation marker')
    if (dirs is not None and actual_dirs != dirs) or files != expected:
        raise ValueError('Unexpected APP directory tree, file name or file SHA-256')
    info.update(app_members=len(files), marker=marker)
    return info, actual_dirs


def audit_run(control, run, candidate, stock, *, expected_header, expected_payload,
              rc2_history=False, expected_evidence=None):
    installed = expected_files(candidate, (expected_header, expected_payload), 123)
    original = expected_files(stock, ARCHIVE_HASHES, 119)
    image = bytearray((526336 - FIRST_FAT) * 512)
    with control.open('rb') as src:
        prefix = src.read(FIRST_FAT * 512)
        if src.readinto(image) != len(image) or src.read(1):
            raise ValueError('Unexpected control extent')
    digest = sha256(prefix)
    digest.update(image)
    if digest.hexdigest() != CONTROL:
        raise ValueError('Expected pristine synthetic DiskA')
    parts = disk_partition_ranges(prefix[:512])
    initial, dirs = check_image(image, original, None, False)
    evidence = sha256()
    results = {}
    seeds = 0
    for stage in STAGES:
        folder = run / stage
        raw = (folder / 'report.json').read_bytes()
        serial = (folder / 'oem.serial.log').read_bytes()
        report = json.loads(raw)
        counts = validate_stage(report, serial, parts, stage, seeds)
        evidence.update(sha256(raw).digest())
        evidence.update(sha256(serial).digest())
        row = {'writes_by_partition': counts, 'predecessor_sectors': seeds,
               'serial_bytes_truncated': report['serial_capture']['truncated_bytes'],
               'open_partition_failures': serial.count(b'OpenPartition fail!!! (err:2)')}
        if rc2_history and stage.startswith('cold-'):
            row['scope'] = 'RC2 historical ranges only. Cold settings not inherited.'
        else:
            row['journal_sha256'] = replay(folder, report['overlay_lba_ranges'], image)
            evidence.update(bytes.fromhex(row['journal_sha256']))
            seeds += sum(counts)
        if not stage.startswith('cold-'):
            expected = installed if stage in ('apply', 'rollback-prepare') else original
            info, _ = check_image(image, expected, dirs, stage.endswith('prepare'))
            row.update(info)
        else:
            # validate_stage forbids any DiskA write on either USB-less cold boot.
            row['disk_a_unchanged'] = True
        if stage in ('apply', 'rollback-apply'):
            whole = sha256(prefix)
            whole.update(image)
            row['compact_sha256'] = whole.hexdigest()
            row['file_sha256'] = expected
        results[stage] = row
    seal = evidence.hexdigest()
    if (rc2_history and seal != RC2_EVIDENCE) or (expected_evidence and seal != expected_evidence):
        raise ValueError('Evidence SHA-256 mismatch')
    return {'evidence_sha256': seal, 'candidate_sha256': [expected_header, expected_payload],
            'initial': initial, 'stages': results, 'cold_journals_checked': not rc2_history,
            'scope': 'Offline normal restore on synthetic PC DiskA only. Hardware HOLD.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('control', 'run', 'candidate', 'stock'):
        parser.add_argument(arg, type=Path)
    parser.add_argument('--expected-header', required=True)
    parser.add_argument('--expected-payload', required=True)
    parser.add_argument('--expected-evidence', help='Compare against an earlier trusted run digest')
    parser.add_argument('--rc2-history', action='store_true', help='Only the sealed RC2 run lacks cold journals')
    print(json.dumps(audit_run(**vars(parser.parse_args())), indent=2))
