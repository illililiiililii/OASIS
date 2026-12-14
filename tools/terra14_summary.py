"""Summarize validated virtual-phone runs; output timing and hashes, not pixels or credentials."""
import argparse
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import mean, median
from collections import Counter

from av13_compare import collect
from av13_report import report


def stats(values):
    ordered = sorted(values)
    return dict(n=len(values), mean=mean(values), median=median(values),
                p95=ordered[ceil(.95 * len(ordered)) - 1], maximum=ordered[-1])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('roots', nargs='+', type=Path)
    p.add_argument('--output', required=True, type=Path)
    args = p.parse_args()
    runs, reference = [], None
    for root in args.roots:
        row, trace = collect(root)
        prefix = trace[:36]
        if len(prefix) != 36:
            raise ValueError('Expected 36 matching inputs')
        hashes = [r['h264_sha256'] for r in prefix]
        if reference is None:
            reference = hashes
        if reference != hashes:
            raise ValueError('Input stream mismatch')
        edges = report([json.loads(line) for line in
                        (root/'virtual-phone.av13.jsonl').read_bytes().splitlines()])
        totals=Counter()
        for line in (root/'field-diagnostics.log').read_text().splitlines():
            _,key,x,y=line.split()
            if key in ('perf_ms_frames','display_dropped_suppressed','decode_calls_ms',
                       'bgra_gdi_ms','ddraw_submit_ok','vid_init_try_ok',
                       'vid_decode_try_ok','vid_fail_sw_pictures'):
                totals[key+'_a']+=int(x)
                totals[key+'_b']+=int(y)
        runs.append(dict(run=root.name, summary=row,
                         field_totals=totals,
                         ack_host_ms=stats([r['ack_ms'] for r in prefix]),
                         ack_guest_ms=stats([r['guest_ticks']*1000/32768 for r in prefix]),
                         packets=[dict(index=i, sha256=r['h264_sha256'], host_ack_ms=r['ack_ms'],
                                       guest_ticks=r['guest_ticks']) for i,r in enumerate(prefix)],
                         rear=edges))
    result = dict(scope='WinCE emulator, virtual USB phone and synthetic rear camera; no physical DSP',
                  source_hashes_sha256=sha256(b''.join(bytes.fromhex(h) for h in reference)).hexdigest(),
                  runs=runs)
    with args.output.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
        f.write('\n')


if __name__ == '__main__':
    main()
