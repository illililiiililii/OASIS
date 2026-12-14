"""Convert buffered guest trace to message-level metrics, without inferring LCD scanout."""
import argparse
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'docs/research/aa-pipeline-profiling'))
from parse_trace import parse, elapsed

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('log', type=Path)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args()
data = a.log.read_text(encoding='ascii')
records, dropped = parse(data)
for line in data.splitlines():
    parts = line.split()
    if len(parts) != 4 or parts[1] not in ('trace_decode_cost','trace_copy_cost','trace_send_cost'):
        continue
    _, event, ident, value = parts
    ident, value = int(ident), int(value)
    if ident not in records or event in records[ident]:
        raise ValueError('Cost event has no unique traced message')
    records[ident][event] = value
fields = ['message_id','trace_dropped','assembly_ms','push_ms','ack_ms',
          'assembly_end_to_ack_end_ms','decode_ms','copy_ms','send_ms']
with a.output.open('x', encoding='utf-8', newline='') as f:
    out = csv.DictWriter(f, fieldnames=fields)
    out.writeheader()
    for ident, row in sorted(records.items()):
        out.writerow(dict(message_id=ident, trace_dropped=dropped,
                          assembly_ms=elapsed(row,'assembly_begin','assembly_end'),
                          push_ms=elapsed(row,'push_begin','push_end'),
                          ack_ms=elapsed(row,'ack_begin','ack_end'),
                          assembly_end_to_ack_end_ms=elapsed(row,'assembly_end','ack_end'),
                          decode_ms=row.get('trace_decode_cost'),copy_ms=row.get('trace_copy_cost'),
                          send_ms=row.get('trace_send_cost')))
