"""Correlate read-only host I/O observations with a recorded stock FAT extent."""
import argparse
import json
from pathlib import Path


def summarize(probe, cluster):
    events = {event['event']: event for event in probe['events']}
    extent = events['fat-extent-trace']['data']
    reads = events['fat-read-trace']['data']
    io = events['mmc-host-io-trace']['data']
    for label, data in (('extent', extent), ('read', reads)):
        if any(data[key] for key in ('errors', 'dropped', 'unmatched', 'pending')) or data['halted']:
            raise ValueError(f'incomplete {label} trace')
    if io['dropped'] or io['observation_errors']:
        raise ValueError('incomplete host IO trace')
    candidates = [r for r in extent['records'] if r['first_cluster'] == cluster and r['target_fsd_read_scope']]
    if len(candidates) != 1:
        raise ValueError('target extent is missing or ambiguous')
    target = candidates[0]
    start, end = target['host_start'], target['host_end']
    enclosing = [r for r in reads['records'] if r['owner_id'] == target['owner_id'] and
                 r['host_start'] <= start <= end <= r['host_end']]
    if len(enclosing) != 1:
        raise ValueError('target read is missing or ambiguous')
    selected = [r for r in io['records'] if r['start_ns'] >= start * 1e9 and r['end_ns'] <= end * 1e9]
    crossing = [r for r in io['records'] if r['start_ns'] < end * 1e9 and r['end_ns'] > start * 1e9
                and (r['start_ns'] < start * 1e9 or r['end_ns'] > end * 1e9)]
    stats = {}
    for kind in ('seek', 'read'):
        rows = [r for r in selected if r['operation'] == kind]
        stats[kind] = {'count': len(rows), 'failed': sum(not r['success'] for r in rows),
                       'wall_s': sum(r['end_ns'] - r['start_ns'] for r in rows) / 1e9,
                       'thread_cpu_s': sum(r['thread_cpu_ns'] for r in rows) / 1e9,
                       'returned_bytes': sum(r['returned_bytes'] or 0 for r in rows)}
    return {'scope': 'fully enclosed host backing-file calls; not physical IO latency or guest CPU time',
            'extent': target, 'target_fsd_read': enclosing[0], 'crossing_calls_excluded': len(crossing),
            'calls': stats}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('probe', type=Path)
    parser.add_argument('--cluster', type=int, default=322478)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    data = summarize(json.loads(args.probe.read_text(encoding='utf-8')), args.cluster)
    with args.out.open('x', encoding='utf-8') as out:
        json.dump(data, out, indent=2)


if __name__ == '__main__':
    main()
