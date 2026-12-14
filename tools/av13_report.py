"""Split a bench reverse interval into host and virtual WinCE clocks."""
import json
from pathlib import Path
from sys import argv


def report(rows):
    if not rows or rows[0]['event']!='observer':
        raise ValueError('Missing timebase')
    for a,b in zip(rows,rows[1:]):
        if any(a[k]>b[k] for k in ('t','ticks','cpu','read','uart','frames','rejected')):
            raise ValueError('Clock or counter reset')
    edges=[i for i,r in enumerate(rows) if r['event'] in ('on','off')]
    if not edges:
        raise ValueError('No reverse transitions')
    results=[]
    for i,start in enumerate(edges):
        data=rows[start:edges[i+1] if i+1<len(edges) else None]
        origin=data[0]
        if origin['event']=='off' and i==0:
            continue
        if i and origin['event']==rows[edges[i-1]]['event']:
            raise ValueError('Repeated transition')
        if any(r['rate']!=origin['rate'] for r in data):
            raise ValueError('Mixed virtual rates in a single interval')
        def delta(r):
            return dict(host_ms=round((r['t']-origin['t'])*1000,2),
                        guest_ms=round((r['ticks']-origin['ticks'])*1000/32768,2),
                        cpu_ms=round((r['cpu']-origin['cpu'])*1000,2),
                        bytes_read=r['read']-origin['read'],
                        captures=r['frames']-origin['frames'])
        result=dict(edge=origin['event'],rate=origin['rate'],
                    timeline=[dict(event=r['event'],**delta(r)) for r in data])
        if origin['event']=='on':
            stages=['rx_on','sys','av','check','open','init','signal','overlay','show']
            pending=iter(stages)
            required=next(pending)
            for r in data:
                if r['event']=='lcd':
                    break
                if r['event']==required:
                    required=next(pending,None)
            result['missing_or_unordered']=required
            frames=[r for r in data if r['event']=='lcd']
            seen=[r['number'] for r in frames]
            result['numbers']=seen
            captured=next((r for r in data if r['event']=='capture'),None)
            result['two_new_samples']=bool(
                rows[0].get('pixels')=='P6' and len(set(seen))>=2 and captured and result['missing_or_unordered'] is None and
                captured['ticks']<=frames[0]['ticks'] and
                origin['frames']<frames[0]['frames']<frames[1]['frames'] and
                frames[1]['rejected']==origin['rejected'] and
                any(r['event']=='rx_on' and r['ticks']<=frames[0]['ticks'] for r in data))
        else:
            expected=iter(('rx_off','resume','decode','dd','changed','changed'))
            wanted=next(expected)
            for r in data:
                if r['event']==wanted:
                    wanted=next(expected,None)
            result['aa_restart_and_changes']=wanted is None and rows[0].get('pixels')=='P6'
        results.append(result)
    return results


if __name__=='__main__':
    print(json.dumps(report([json.loads(line) for line in Path(argv[1]).read_bytes().splitlines()]),indent=2))
