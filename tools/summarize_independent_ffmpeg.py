"""Summarize fixture data; values are emulator-host time, not display FPS."""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    data = [json.loads(line) for line in args.source.read_text(encoding='utf-8-sig').splitlines()]
    rows = []
    for run, d in enumerate(data[1:], 1):
        values = sorted(d['ack_ms'])
        rows.append(dict(run=run, mode=d['mode'], frames=d['presented'],
                         ack_count=len(values), ack_fps=1000*len(values)/sum(values),
                         ack_mean_ms=statistics.mean(values), ack_median_ms=statistics.median(values),
                         ack_p95_ms=values[math.ceil(.95*len(values))-1], ack_max_ms=max(values),
                         host_frame_cpu_mean_ms=statistics.mean(d['frame_cpu_ns'])/1e6,
                         local_peak_bytes=d['local_peak'], ff_input_copied_bytes=d['au_copy'],
                         ff_frames=d['ff_frames'], vid1_open_attempts=d['vid1_open_attempts'],
                         ff_heap_left=d['elf_left'], dll_sha256=d['dll']))
    with args.output.open('x', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    main()
