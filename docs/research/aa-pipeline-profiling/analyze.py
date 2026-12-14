"""Summarize measure_ce_pipeline JSON; times are host fixture ACK latencies, not FPS."""
import argparse
import csv
import json
import math
import statistics
from pathlib import Path


def summarize(data):
    rows = []
    for number, run in enumerate(data['runs'], 1):
        values = run['ack_ms']
        if not values or len(values) != run['frames']:
            raise ValueError('frame and latency counts differ')
        ordered = sorted(values)
        stages = run['host_wall_ns_excluding_nested_stages']
        rows.append(dict(run=number, dll_sha256=run['dll'], worker=run['worker'],
                         frames=run['frames'], mean_ack_ms=statistics.mean(values),
                         median_ack_ms=statistics.median(values),
                         p95_ack_ms=ordered[math.ceil(.95 * len(ordered)) - 1],
                         max_ack_ms=max(values), peak_tracked_bytes=run['peak'],
                         bulk_requests=sum(run.get('video_read_requests', {}).values()),
                         decode_ms_per_frame=stages['h264bsdDecode'] / 1e6 / run['frames'],
                         bgra_ms_per_frame=stages['i30_bgra_blocks'] / 1e6 / run['frames'],
                         pixels_sha256=run['pixels']))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    rows = summarize(json.loads(args.input.read_text(encoding='utf-8')))
    with args.output.open('w', encoding='utf-8', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
