"""Group virtual MMC request sectors by guest-tick phase and MBR partition."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
from hashlib import sha256


def fat_geometry(document, disk, app):
    trace = next(e['data'] for e in document['events'] if e['event'] == 'mmc-read-trace')
    with disk.open('rb') as file:
        disk_mbr = file.read(512)
    with app.open('rb') as file:
        app_hash = sha256()
        for chunk in iter(lambda: file.read(1024 * 1024), b''):
            app_hash.update(chunk)
    if sha256(disk_mbr).hexdigest() != trace['partitions']['mbr_sha256']:
        raise ValueError('Disk MBR differs from observed run')
    if app_hash.hexdigest() != document['input']['app_sha256']:
        raise ValueError('APP image differs from observed run')
    geometry = []
    for entry in trace['partitions']['entries']:
        path = app if entry['index'] == 1 else disk
        with path.open('rb') as file:
            file.seek(entry['start'] * 512)
            b = file.read(512)
        if len(b) != 512 or b[510:] != b'\x55\xaa':
            continue
        size, reserved = struct.unpack_from('<H', b, 11)[0], struct.unpack_from('<H', b, 14)[0]
        clusters, fats, fat_size = b[13], b[16], struct.unpack_from('<I', b, 36)[0]
        if (size != 512 or not clusters or clusters & (clusters - 1) or not reserved or
                not fats or not fat_size or reserved + fats * fat_size >= entry['sectors']):
            continue
        geometry.append({'index': entry['index'], 'start': entry['start'], 'reserved': reserved,
                         'fats': fats, 'fat_sectors_each': fat_size, 'sectors_per_cluster': clusters,
                         'boot_sector_sha256': sha256(b).hexdigest()})
    return geometry


def summarize(document, geometry=None):
    trace = next(e['data'] for e in document['events'] if e['event'] == 'mmc-read-trace')
    markers = {e['event']: e['ticks'] for e in document['events'] if 'ticks' in e}
    partitions = trace['partitions']['entries']
    first = trace['first_lba']
    if trace['errors'] or trace['dropped']:
        raise ValueError('Trace is incomplete')
    results = {}
    for begin, end in (('navi-step1-start', 'navi-step1-end'),
                       ('navi-init-map-start', 'navi-init-map-section-end')):
        lo, hi = markers[begin], markers[end]
        if hi < lo:
            raise ValueError('Marker order is invalid')
        rows = [r for r in trace['records'] if lo <= r['ticks'] < hi]
        sectors, requests = Counter(), Counter()
        for row in rows:
            start, count = row['lba'] - first, row['sectors']
            if count <= 0:
                raise ValueError('Invalid sector count')
            remainder = count
            for p in partitions:
                overlap = max(0, min(start + count, p['start'] + p['sectors']) - max(start, p['start']))
                if overlap:
                    key = f"partition-{p['index']}"
                    sectors[key] += overlap
                    requests[key] += 1
                    remainder -= overlap
            if remainder < 0:
                raise ValueError('Overlapping MBR partitions')
            if remainder:
                sectors['outside'] += remainder
                requests['outside'] += 1
        group = {'requests': len(rows), 'sector_count': dict(sectors),
                 'request_intersections': dict(requests)}
        if geometry is not None:
            regions, fat_single = Counter(), {}
            for row in rows:
                start, count = row['lba'] - first, row['sectors']
                for p in geometry:
                    fat_start = p['start'] + p['reserved']
                    fat_end = fat_start + p['fats'] * p['fat_sectors_each']
                    overlap = max(0, min(start + count, fat_end) - max(start, fat_start))
                    if overlap:
                        key = f"partition-{p['index']}-fat"
                        regions[key] += overlap
                        if count == 1:
                            fat_single.setdefault(key, []).append(row)
            runs = {}
            for key, entries in fat_single.items():
                streaks = []
                for entry in entries:
                    if streaks and entry['lba'] == streaks[-1][-1]['lba'] + 1:
                        streaks[-1].append(entry)
                    else:
                        streaks.append([entry])
                best = max(streaks, key=len)
                start_index = next(i for i, row in enumerate(rows) if row is best[0])
                end_index = next(i for i, row in enumerate(rows) if row is best[-1])
                runs[key] = {'requests': len(entries), 'unique_sectors': len({e['lba'] for e in entries}),
                             'longest_filtered_lba_run_requests': len(best),
                             'interleaved_other_requests': end_index - start_index + 1 - len(best),
                             'first_image_lba': best[0]['lba'] - first,
                             'last_image_lba': best[-1]['lba'] - first,
                             'host_span_s': best[-1]['host_monotonic'] - best[0]['host_monotonic'],
                             'guest_tick_span': best[-1]['ticks'] - best[0]['ticks']}
            group.update(fat_sectors=dict(regions), fat_single_sector_runs=runs)
        results[begin + '..' + end] = group
    return {'scope': trace['scope'], 'first_lba': first,
            'mbr_sha256': trace['partitions']['mbr_sha256'], 'geometry': geometry, 'groups': results}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('probe', type=Path)
    parser.add_argument('--disk', type=Path)
    parser.add_argument('--app', type=Path)
    args = parser.parse_args()
    if (args.disk is None) != (args.app is None):
        parser.error('--disk and --app must be supplied together')
    doc = json.loads(args.probe.read_text(encoding='utf8'))
    geometry = fat_geometry(doc, args.disk, args.app) if args.disk else None
    print(json.dumps(summarize(doc, geometry), indent=2))
