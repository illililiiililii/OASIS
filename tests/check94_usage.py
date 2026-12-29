"""Reconcile wall intervals, per-window thread times and exact guest samples."""
import json
from itertools import pairwise,groupby
from statistics import mean
from check92_pair import WORK,ledger


def calculate(rows,guest):
    assert len(rows)>1
    gaps=[y['wall']-x['wall'] for x,y in pairwise(rows)]
    assert min(gaps)>0
    for r in rows:
        data=guest[r['guest']]
        assert data[4]==r['lcd'] and data[9:14]==[1,1,1,0,0]
        assert len(r['load'])==12 and all(0<=x<=100 for x in r['load'])
    assert all(b['guest']>=a['guest'] and b['lcd']>=a['lcd'] and b['video']>=a['video']
               and b['display'][0]>=a['display'][0] for a,b in pairwise(rows))
    a,b=rows[0],rows[-1]
    first,last=guest[a['guest']],guest[b['guest']]
    dt=last[0]-first[0]
    wall=b['wall']-a['wall']
    assert dt>0 and wall>0
    def cost(k):
        f=lambda field: [r[k][field] for r in rows]
        def load(field):
            values=f(field)
            assert all(y>=x for x,y in pairwise(values))
            return round(100*(values[-1]-values[0])/wall,3)
        def span(field):
            x=f(field)
            return [min(x),max(x)]
        counter='process_cpu' if 'process_cpu' in a[k] else 'cpu'
        return dict(cpu_pct=load(counter),source=counter,ui_pct=load('ui'),heaviest_pct=load('top'),
                    handles=span('handles'),threads=span('threads'),rss_mib=span('mib'),
                    minimized=sum(f('minimized')))
    # Timestamp the first observation of each new display ledger entry.
    # CPU measurements are sampled and have approximately 1 s uncertainty.
    display=[next(g) for _,g in groupby(rows,lambda r:r['display'][0])]
    intervals=[]
    for x,y in pairwise(display):
        prior,end=x['display'][0],y['display'][0]
        intervals.append(dict(start=prior,seconds=round(end-prior,3),ui_frames=int(y['display'][1]),
                              lcd_delta=y['lcd']-x['lcd'],video_delta=y['video']-x['video'],
                              ui_cpu_ms=round((y['window']['ui']-x['window']['ui'])*1000,2),
                              levels_ui_ms=round((y['levels']['ui']-x['levels']['ui'])*1000,2)))
    assert intervals
    return dict(observations=len(rows),wall_s=round(wall,3),max_probe_step=round(max(gaps),3),
                host_load_pct=[round(mean(x),1) for x in zip(*(r['load'] for r in rows[1:]),strict=True)],
                main=cost('window'),levels=cost('levels'),guest_span_s=round(dt,3),
                guest_rate=round((last[1]-first[1])/32768/dt,5),lcd_delta=last[4]-first[4],
                video_delta=b['video']-a['video'],complete_display_intervals=len(intervals),
                ui_fps=round(sum(i['ui_frames'] for i in intervals)/sum(i['seconds'] for i in intervals),3),
                max_display_interval=max(intervals,key=lambda r:r['seconds']),
                delayed=[r for r in intervals if r['seconds']>18])


def read(stem,number,*,count=None):
    if not __debug__ or not stem.isdecimal() or not number.isdecimal():
        raise ValueError('numbered counters required')
    lines=(WORK/('windowStudy'+stem+'.out')).read_bytes().splitlines()
    if count is None:
        assert not (WORK/('windowStudy'+stem+'.err')).stat().st_size
    else:
        assert 1<count<=len(lines)
    return calculate([json.loads(x) for x in lines[:count]],ledger(number))


if __name__=='__main__':
    import sys
    print(json.dumps(read(*sys.argv[1:]),indent=2,allow_nan=False))
