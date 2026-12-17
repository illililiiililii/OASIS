"""Synthetic paired BytesIO boundary overhead; no storage or guest claim."""
import argparse
from io import BytesIO
import json
from statistics import median
from time import perf_counter
from oasis_mmc_host_io_trace import HostIoTrace


def run(count, enabled):
    backing = BytesIO(bytes(8192))
    source = HostIoTrace(backing, capacity=count * 2) if enabled else backing
    begin = perf_counter()
    for _ in range(count):
        source.seek(0)
        if len(source.read(512)) != 512:
            raise RuntimeError('short synthetic read')
    elapsed = perf_counter() - begin
    if enabled and (source.dropped or source.observation_errors or len(source.records) != count * 2):
        raise RuntimeError('incomplete observer')
    return elapsed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--count', type=int, default=10000)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    if args.count < 1:
        parser.error('count must be positive')
    rows = []
    for order in ((False, True), (True, False), (False, True)):
        for enabled in order:
            rows.append({'enabled': enabled, 'elapsed_s': run(args.count, enabled)})
    medians = {str(enabled): median(r['elapsed_s'] for r in rows if r['enabled'] == enabled)
               for enabled in (False, True)}
    with open(args.out, 'x', encoding='utf-8') as out:
        json.dump({'scope': 'BytesIO seek/read in-process only, not a guest or physical IO benchmark',
                   'iterations_per_run': args.count, 'runs': rows, 'median_s': medians}, out, indent=2)


if __name__ == '__main__':
    main()
