"""Summarize post-release heap snapshots from one isolated C64x+ worker."""
import json
from pathlib import Path
from statistics import median
from oasis85_soak import report as previous


def report(rows,cycles,frames):
    result=previous(rows,cycles,frames,heap=True,reset=True)
    width=result['window']
    fields=('allocated','committed','reserved','slack')
    samples=[]
    for row in rows:
        h=row['heaps86']
        if (any(type(h[k]) is not int or h[k]<0 for k in ('count',*fields))
                or not h['count'] or not 0<h['allocated']<=h['committed']<=h['reserved']
                or h['committed']-h['allocated']!=h['slack']):
            raise ValueError('inconsistent process heaps')
        # HeapSummary and VirtualQuery are independent observations. Even
        # default and process-wide snapshots occur at slightly different times.
        samples.append(dict(h,private_less_heap_commit=row['private']-h['committed'],
                            extra_commit=h['committed']-row['heap85']['committed']))
    result['process_heaps']={}
    for key in samples[0]:
        data=[s[key] for s in samples]
        first,last=median(data[:width]),median(data[-width:])
        result['process_heaps'][key]=dict(early=first,late=last,delta=last-first,
                                            low=min(data),peak=max(data),last=data[-1])
    # Include the partial tail as a separate descriptive window.
    result['bands']=[]
    for i in range(0,cycles,width):
        stop=min(cycles,i+width)
        cut=samples[i:stop]
        result['bands'].append(dict(start=i+1,end=stop,
            private=median(r['private'] for r in rows[i:stop]),
            **{key:median(s[key] for s in cut) for key in ('count','allocated','committed','slack')}))
    return result


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path)
    p.add_argument('cycles',type=int)
    p.add_argument('frames',type=int)
    a=p.parse_args()
    data=a.file.read_text(encoding='utf-8-sig')
    if not data.endswith('\n'):
        p.error('last cycle incomplete')
    print(json.dumps(report([json.loads(x) for x in data.splitlines()],a.cycles,a.frames),indent=2))
