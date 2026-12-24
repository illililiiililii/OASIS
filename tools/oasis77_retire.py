"""Attribute observed DSP leases by epoch and sequence, never by IRQ counts alone."""
import json
from pathlib import Path
from statistics import median
import sys


def retire(rows):
    events=[]
    keys=set()
    painted=[]
    stopped=0
    final=None
    for row in rows:
        event=row['event']
        if event=='end':
            if final is not None:
                raise ValueError('duplicate end')
            final=row
            continue
        if event not in ('ack','stop-retired72'):
            continue
        if final is not None:
            raise ValueError('late return')
        if event=='ack':
            if not row.get('output_pa'):
                continue
            if (row['output_pa']!=0x8364b000 or not row['fenced'] or row['missing']):
                raise ValueError('different or incomplete output contract')
            key=row['epoch72'],row['seq']
            irq,release=row['irq_ack'],row['retired']
            painted.append(row)
        else:
            key=row['epoch'],row['seq']
            irq,release=row['irq'],row['released_at']
            stopped+=1
        if key in keys or not 0<row['submit']<=row['reply']<=irq<=release<=row['ticks']:
            raise ValueError('identity or clock')
        keys.add(key)
        events.append((row['submit'],release))
    if (not final or not painted or not final['released'] or final['sw'] or
        final['reason']!='authenticated local exit' or final['stop']!='guest_stopped' or
        not final['irq26']==final['received']==final['acknowledged'] or
        not final['retired']==final['pictures']>=len(keys)):
        raise ValueError('incomplete session')
    events.sort()
    if any(a[1]>b[0] for a,b in zip(events,events[1:])):
        raise ValueError('overlap before return')
    delta={}
    for a,b in (('reply','irq_ack'),('irq_ack','retired'),('retired','ticks')):
        spans=[r[b]-r[a] for r in painted]
        delta[a+'_'+b]=[min(spans),median(spans),max(spans)]
    return dict(observed_output=len(painted),stop_only=stopped,
                aggregate_only=final['retired']-len(keys),pictures=final['pictures'],
                irq=final['irq26'],ticks=delta)


if __name__=='__main__':
    for name in sys.argv[1:]:
        with Path(name).open(encoding='utf8') as f:
            print(json.dumps(retire(map(json.loads,f))))
