"""Summarize post-release heap snapshots from one isolated C64x+ worker."""
import json
from pathlib import Path
from statistics import median
from oasis85_soak import report as previous


def arenas(rows,width):
    """Compare totals, not allocation identities. VirtualQuery can split one reservation."""
    samples=[]
    for r in rows:
        m=r['memory85']
        parts=m.get('arenas86')
        if type(parts)!=list:
            raise ValueError('missing allocation snapshot')
        total=sum(m[k] for k in ('code','writable','other'))
        groups={}
        committed=pieces=0
        for a in parts:
            if type(a)!=dict or set(a)!={'span','committed','pieces'}:
                raise ValueError('unexpected range fields')
            size,used,n=(a[k] for k in ('span','committed','pieces'))
            if (any(type(k)!=int for k in (size,used,n)) or size<4<<20 or size%4096
                    or not 0<=used<=size or used%4096 or not 0<=n<=used//4096 or bool(used)!=bool(n)):
                raise ValueError('inconsistent range')
            committed+=used
            pieces+=n
            groups[size]=groups.get(size,0)+used
        if committed>total or pieces>m['regions']:
            raise ValueError('allocation totals')
        samples.append(dict(cycle=r['cycle'],private=r['private'],large=committed,
                small=total-committed,heap_commit=r['heaps86']['committed'],
                heap_used=r['heaps86']['allocated'],groups=groups))
    peak=max(range(len(samples)),key=lambda i:samples[i]['private'])
    step=max(range(1,len(samples)),key=lambda i:abs(samples[i]['private']-samples[i-1]['private']))
    out=dict(cutoff=4<<20,private_peak_cycle=peak+1,largest_step={},medians={})
    for k in ('private','large','small','heap_commit','heap_used'):
        x=[s[k] for s in samples]
        out['medians'][k]=[median(x[:width]),median(x[-width:])]
        out['largest_step'][k]=x[step]-x[step-1]
    left,right=samples[step-1],samples[step]
    out['largest_step'].update(before=step,after=step+1,by_reservation_bytes={
        str(size):right['groups'].get(size,0)-left['groups'].get(size,0)
        for size in sorted(left['groups'].keys()|right['groups'].keys())})
    out['around_peak']=[{k:v for k,v in a.items() if k!='groups'}
                        for a in samples[max(0,peak-1):peak+2]]
    return out


def report(rows,cycles,frames,*,require_ranges=False):
    result=previous(rows,cycles,frames,heap=True,reset=True)
    width=result['window']
    if require_ranges or any('arenas86' in r['memory85'] for r in rows):
        result['private_ranges']=arenas(rows,width)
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
    p.add_argument('--ranges',action='store_true',help='require an anonymous mapping snapshot at each cycle')
    a=p.parse_args()
    data=a.file.read_text(encoding='utf-8-sig')
    if not data.endswith('\n'):
        p.error('last cycle incomplete')
    print(json.dumps(report([json.loads(x) for x in data.splitlines()],a.cycles,a.frames,
                            require_ranges=a.ranges),indent=2))
