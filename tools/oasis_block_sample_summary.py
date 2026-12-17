"""Summarize periodic guest block samples by recorded guest-tick markers.

This measures sampled scheduled-service entries, not host CPU time or an
unbiased histogram of all guest instructions.
"""
import argparse
from collections import Counter
import json
from pathlib import Path


def summarize(document):
    blocks = next(event['data'] for event in document['events'] if event['event'] == 'block-sampler')
    rows = blocks['samples']
    rate = document['conditions']['clock_units_per_s']
    markers = {event['event']: event['ticks'] for event in document['events'] if 'ticks' in event}
    if rate <= 0 or any(a['units'] > b['units'] for a, b in zip(rows, rows[1:])):
        raise ValueError('Clock assumptions for sample grouping are invalid')
    groups = {}
    for first, last in (('navi-step1-start', 'navi-step1-end'),
                        ('navi-init-map-start', 'navi-init-map-section-end')):
        start, end = markers[first], markers[last]
        if end < start:
            raise ValueError('Marker order is invalid')
        selected = [row for row in rows if start <= row['units'] * 32768 // rate < end]
        modules = Counter((row['module'] or {}).get('name', '<unresolved>') for row in selected)
        pcs = Counter(((row['module'] or {}).get('name', '<unresolved>'), row['pc']) for row in selected)
        groups[first + '..' + last] = {
            'start_tick': start, 'end_tick': end, 'samples': len(selected),
            'module_counts': dict(modules),
            'top_pcs': [{'module': name, 'pc': pc, 'count': count}
                        for (name, pc), count in pcs.most_common(15)]}
    return {'scope': 'periodic scheduled-service samples; not host CPU time',
            'stride': blocks['stride'], 'eligible': blocks['eligible'],
            'attempts': blocks['attempts'], 'errors': blocks['errors'], 'groups': groups}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('probe', type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(json.loads(args.probe.read_text(encoding='utf8'))), indent=2))
