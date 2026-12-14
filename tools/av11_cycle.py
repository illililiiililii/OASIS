"""Replay only observed PC sector sets for an independent post-install comparison."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from struct import pack

from av10_gate import (PAIR, ROOT, COLD, JOURNALS, check, digest, disk_partition_ranges,
                       read_update_journal)
from av9_inventory import snapshot
from av10_keep import LAB, OFFICIAL, OEM, TARGET, hashes, load


def overlay(volume, parts, path, rb, size):
    first, last = parts[0]['lba']
    pin = digest(path.read_bytes())
    entries = read_update_journal(path, parts)
    records = sha256()
    touched = app = 0
    for sector, data in entries.items():
        records.update(pack('<I', sector))
        records.update(data)
        if first <= sector <= last:
            offset = (sector - first)*512
            volume[offset:offset+512] = data
            app += 1
            touched += rb <= sector < rb + size
    if records.hexdigest() != pin or digest(path.read_bytes()) != pin:
        raise ValueError('Changed or unordered journal')
    return dict(sha256=pin, app=app, settings=len(entries)-app, rb=touched)


def inventory(folder, pins):
    pair = load(folder)
    if tuple(map(digest, pair)) != pins:
        raise ValueError('Unexpected archive')
    return {k:bytes.fromhex(h) for k,h in hashes(pair).items()}


def compare(media, disk, names, pins):
    if len(names) != len(pins) or len(names) not in (3, 6):
        raise ValueError('Require one or two full cycles after initial install')
    first = [LAB/name/'writes.bin' for name in ('keep-prepared', 'keep-applied', 'cold11')]
    source, image = check(media, disk, first)
    parts = disk_partition_ranges(image[:512])
    volume = bytearray(image[2048*512:])
    official = inventory(OEM/'GD13MY', OFFICIAL)
    trial = inventory(ROOT/'archive', PAIR)
    trial[TARGET] = official[TARGET]
    stages = []
    for i,(name, pin) in enumerate(zip(names, pins, strict=True)):
        record = overlay(volume, parts, LAB/name/'writes.bin',
                         source['start'], source['retained']['clusters'])
        if record['sha256'] != pin:
            raise ValueError('Incorrect journal order or identity')
        if i % 3 != 0:
            layout = snapshot(volume, 'rollback' if i < 3 else 'apply', official, trial)
            record['layout'] = layout
        stages.append(record)
    all_inputs = first + [LAB/name/'writes.bin' for name in names]
    if [digest(p.read_bytes()) for p in all_inputs] != [*JOURNALS, COLD, *pins]:
        raise ValueError('Backing files changed')
    retained = all(not r['rb'] and ('layout' not in r or
                   r['layout']['resources'][TARGET] == source['retained']) for r in stages)
    return dict(initial=source['image'], stages=stages, retained=retained)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('media', type=Path)
    parser.add_argument('disk', type=Path)
    parser.add_argument('stages', nargs='+', help='Recorded stage directory name and SHA-256 joined by =')
    args = parser.parse_args()
    pairs = [s.split('=') for s in args.stages]
    if any(len(pair) != 2 or not pair[0].replace('-', '').isalnum() for pair in pairs):
        raise ValueError('Invalid stage')
    result = compare(args.media, args.disk, *zip(*pairs))
    print(json.dumps(result, indent=2))
    if not result['retained']:
        raise SystemExit(2)
