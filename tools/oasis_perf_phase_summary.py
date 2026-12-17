"""Subtract nested host boundary counters between sampled NAVI log markers."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('probe', type=Path)
    args = parser.parse_args()
    probe = json.loads(args.probe.read_text(encoding='utf-8-sig'))
    snapshots = [e for e in probe['events'] if e.get('phase_metrics') and
                 (e['event'].startswith('navi-') or e['event'] in ('consent-spi-up', 'consent-ack'))]
    intervals = []
    for start, end in zip(snapshots, snapshots[1:]):
        counters = {}
        for name in start['phase_metrics']:
            a, b = start['phase_metrics'][name], end['phase_metrics'][name]
            counters[name] = {key: b[key] - a[key] for key in a}
        intervals.append({'from': start['event'], 'to': end['event'],
                          'wall_s': end['wall_s'] - start['wall_s'],
                          'guest_ticks': end['ticks'] - start['ticks'], 'counters': counters})
    print(json.dumps({'scope': 'Sampled marker intervals, NOT individual function durations; nested '
                                'counters overlap and include instrumentation; OS cached reads; '
                                'Windows per-call CPU timer granularity may be coarse',
                      'conditions': probe['conditions'], 'snapshots': snapshots,
                      'intervals': intervals}, indent=2))


if __name__ == '__main__':
    main()
