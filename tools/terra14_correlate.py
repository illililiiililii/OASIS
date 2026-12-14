"""Correlate single-in-flight host ACKs, guest events and sampled synthetic marker candidates."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'docs/research/aa-pipeline-profiling'))
from parse_trace import parse

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('lcd',type=Path)
p.add_argument('field',type=Path)
p.add_argument('reference',type=Path)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
lcd_raw=a.lcd.read_bytes();field_raw=a.field.read_bytes()
rows=[json.loads(x) for x in lcd_raw.splitlines()]
acks=[x for x in rows if x['event']=='ack']
samples=[x for x in rows if x['event']=='lcd_sample' and not x['reverse']]
trace,dropped=parse(field_raw.decode('ascii'))
guest=[(i,r) for i,r in sorted(trace.items()) if 'push_begin' in r and 'ack_end' in r]
reference=json.loads(a.reference.read_bytes())['runs'][0]['packets']
if dropped or len(acks)!=len(guest) or len(acks)<36:
    raise ValueError('Incomplete trace or ACK count mismatch')
if any(ack['frame']!=i+1 for i,ack in enumerate(acks)):
    raise ValueError('Nonsequential in-flight phone ACKs')
if any(acks[i]['sha256']!=reference[i]['sha256'] for i in range(36)):
    raise ValueError('Different input stream')
offsets=[g['ack_end']-a['ack_ticks']*1000/32768 for a,(_,g) in zip(acks,guest)]
if max(offsets)-min(offsets)>5:
    raise ValueError('Unstable clock mapping; do not pair by order')
out=[]
for index,(ack,(ident,g)) in enumerate(zip(acks,guest)):
    next_send=acks[index+1]['send_host'] if index+1<len(acks) else float('inf')
    expected=(index*11) % 736
    matches=[x for x in samples if ack['send_host']<=x['host']<next_send and
             x['marker_candidate_x']==expected and x['marker_contrast_score']>5000]
    first=matches[0] if matches else None
    out.append(dict(phone_frame=index+1,guest_message_id=ident,h264_sha256=ack['sha256'],
                    expected_synthetic_marker_x=expected,host_send=ack['send_host'],
                    host_ack=ack['ack_host'],guest_assembly_begin_ms=g.get('assembly_begin'),
                    guest_assembly_end_ms=g.get('assembly_end'),guest_push_begin_ms=g.get('push_begin'),
                    guest_push_end_ms=g.get('push_end'),guest_ack_begin_ms=g.get('ack_begin'),
                    guest_ack_end_ms=g.get('ack_end'),
                    first_candidate_host=first['host'] if first else None,
                    candidate_minus_ack_ms=round((first['host']-ack['ack_host'])*1000,3) if first else None))
prefix=out[:36]
result=dict(scope='virtual phone + emulated LCD; order-based guest pairing and heuristic synthetic marker, not panel scanout',
            lcd_sha256=sha256(lcd_raw).hexdigest(),field_sha256=sha256(field_raw).hexdigest(),
            trace_dropped=dropped,host_acks=len(acks),guest_ack_pairs=len(guest),
            guest_ack_minus_virtual_ticks_ms=dict(minimum=min(offsets),median=statistics.median(offsets),maximum=max(offsets)),
            first36_marker_matches=sum(r['first_candidate_host'] is not None for r in prefix),
            first36_candidates_before_ack=sum(r['candidate_minus_ack_ms'] is not None and r['candidate_minus_ack_ms']<0 for r in prefix),
            frames=out)
with a.output.open('x',encoding='utf-8') as f:
    json.dump(result,f,indent=2); f.write('\n')
