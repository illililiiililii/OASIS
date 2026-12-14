"""Check guest trace ordering of ACK and the next assembled video message."""
import argparse
import json
from pathlib import Path
from statistics import mean
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'docs/research/aa-pipeline-profiling'))
from parse_trace import parse

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('log',type=Path)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
records,dropped=parse(a.log.read_text(encoding='ascii'))
rows=[(i,r) for i,r in sorted(records.items()) if 'push_begin' in r and 'ack_end' in r]
gaps=[]
for (left,prev),(right,nxt) in zip(rows,rows[1:]):
    if 'assembly_begin' not in nxt:
        raise ValueError('Missing next assembly start')
    delta=(nxt['assembly_begin']-prev['ack_end']) & 0xffffffff
    gaps.append(dict(previous_id=left,next_id=right,next_after_ack=delta<2**31,
                     gap_guest_ms=delta if delta<2**31 else None))
valid=[x['gap_guest_ms'] for x in gaps if x['next_after_ack']]
result=dict(scope='guest buffered events in virtual-phone session, not physical USB idle',
            traced_messages=len(records),processed=len(rows),dropped=dropped,pairs=len(gaps),
            next_assembly_after_ack=len(valid),mean_guest_gap_ms=mean(valid) if valid else None,
            minimum_guest_gap_ms=min(valid) if valid else None,maximum_guest_gap_ms=max(valid) if valid else None,
            gaps=gaps)
with a.output.open('x',encoding='utf-8') as f:
    json.dump(result,f,indent=2); f.write('\n')
