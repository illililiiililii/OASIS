"""Diff nested Python boundary counters across one scoped stock FAT extent."""
import argparse
import json
from pathlib import Path


def summarize(probe, cluster=322478):
    events = {e['event']: e for e in probe['events']}
    data = events['fat-extent-trace']['data']
    if any(data[k] for k in ('errors', 'dropped', 'unmatched', 'pending')) or data['halted']:
        raise ValueError('incomplete extent observations')
    matches = [r for r in data['records'] if r['first_cluster'] == cluster and
               r['target_fsd_read_scope'] and 'phase_begin' in r and 'phase_end' in r]
    if len(matches) != 1:
        raise ValueError('target profile missing or ambiguous')
    record = matches[0]
    before, after = record['phase_begin'], record['phase_end']
    if set(before) != set(after):
        raise ValueError('counter sets changed')
    delta = {}
    for key in before:
        if set(before[key]) != set(after[key]):
            raise ValueError('counter fields changed')
        delta[key] = {field: after[key][field] - before[key][field] for field in before[key]}
        if any(value < 0 for value in delta[key].values()):
            raise ValueError('counter regressed')
    return {'scope': 'nested instrumented Python boundaries, includes wrapper overhead; do not sum',
            'extent_wall_s': record['host_end'] - record['host_start'], 'counters': delta}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('probe', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = summarize(json.loads(args.probe.read_text(encoding='utf-8')))
    with args.out.open('x', encoding='utf-8') as output:
        json.dump(result, output, indent=2)


if __name__ == '__main__':
    main()
