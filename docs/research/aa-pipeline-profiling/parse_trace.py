"""Extract buffered guest trace timestamps from measure_ce_pipeline JSON.

Each row is an authenticated video-channel message, not necessarily a picture.
The tick in each trace event's last field is the captured guest GetTickCount;
the first field is the later log-flush tick. Never mix these with host clocks.
"""
import argparse
import csv
import json
from pathlib import Path

EVENTS = ('assembly_begin', 'assembly_end', 'push_begin', 'push_end', 'ack_begin', 'ack_end',
          'dsp_init_begin', 'dsp_init_end', 'dsp_decode_begin', 'dsp_decode_end',
          'fallback_begin', 'fallback_end')


def parse(log):
    records = {}
    dropped = None
    for line in log.splitlines():
        parts = line.split()
        if len(parts) != 4 or not parts[1].startswith('trace_'):
            continue
        _, event, a, b = parts
        if event == 'trace_dropped':
            if dropped is not None:
                raise ValueError('multiple trace sessions in one log')
            dropped = int(a)
            continue
        event = event.removeprefix('trace_')
        if event not in EVENTS:
            continue
        frame, tick = int(a), int(b)
        if not 0 < frame < 2**32 or not 0 <= tick < 2**32:
            raise ValueError('invalid trace value')
        row = records.setdefault(frame, {})
        if event in row:
            raise ValueError('duplicate event for message')
        row[event] = tick
    if dropped is None:
        raise ValueError('trace has no completion record')
    return records, dropped


def elapsed(row, begin, end):
    if begin not in row or end not in row:
        return None
    value = (row[end] - row[begin]) & 0xffffffff
    if value >= 2**31:
        raise ValueError('ambiguous wrap or reversed timestamps')
    return value


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    data = json.loads(args.input.read_text(encoding='utf-8-sig'))
    fields = ['run', 'dll_sha256', 'message_id', 'trace_dropped', *EVENTS,
              'assembly_ms', 'push_ms', 'ack_ms', 'complete_to_ack_ms',
              'dsp_init_ms', 'dsp_decode_ms', 'fallback_ms']
    with args.output.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for index, run in enumerate(data['runs'], 1):
            if not run.get('field_log'):
                raise ValueError('missing trace log')
            records, dropped = parse(run['field_log'])
            for message_id, row in sorted(records.items()):
                writer.writerow(dict(run=index, dll_sha256=run['dll'], message_id=message_id,
                    trace_dropped=dropped, **row,
                    assembly_ms=elapsed(row, 'assembly_begin', 'assembly_end'),
                    push_ms=elapsed(row, 'push_begin', 'push_end'),
                    ack_ms=elapsed(row, 'ack_begin', 'ack_end'),
                    complete_to_ack_ms=elapsed(row, 'assembly_end', 'ack_end'),
                    dsp_init_ms=elapsed(row, 'dsp_init_begin', 'dsp_init_end'),
                    dsp_decode_ms=elapsed(row, 'dsp_decode_begin', 'dsp_decode_end'),
                    fallback_ms=elapsed(row, 'fallback_begin', 'fallback_end')))


if __name__ == '__main__':
    main()
