"""Counter-only report for the first real bt-guide window and the local track."""
from collections import Counter
from itertools import groupby,pairwise
import json
from check92_output_report import verify
from check92_pair import ledger,WORK,ROOT
from oasis75_route import evidence


def report():
    if not __debug__:
        raise ValueError('verification required')
    out=[json.loads(s) for s in (WORK/'outputs6.out').read_bytes().splitlines()]
    phone=[json.loads(s) for s in (ROOT/'meter12-1.out').read_bytes().splitlines()]
    assert not (WORK/'outputs6.err').stat().st_size and not (ROOT/'meter12-1.err').stat().st_size
    start=json.loads((WORK/'trigger16.out').read_bytes())['start']/1000
    assert (len(out),len(phone))==(310,170)
    assert all(0<=y['begin']-x['end']<.05 for x,y in pairwise(out))
    assert all(0<y['wall']-x['wall']<2 for x,y in pairwise(phone))
    records=ledger(12)
    for item in out:
        verify(item)
        ce=records[item['t']]
        assert ce[9:14]==[1,1,1,0,0] and (ce[2],ce[4])==(item['touch'],item['lcd'])
    bins=[list(group) for _,group in groupby(out,lambda r:bool(r['bt_out']))]
    assert [len(x) for x in bins]==[37,74,20,115,64]
    assert all(p['android']['music_route']==['a2dp'] and p['android']['players']['guidance']==0
               and p['boundary']==p['auth']==1 and p['released']==p['closed']==0
               and p['e']==evidence(p) for p in phone)
    assert all(p['e']=='inactive' for p in phone if bins[2][2]['begin']<=p['wall']<=bins[2][-3]['end'])
    lines=(ROOT/'live12.out').read_bytes().splitlines()
    attach=next(line.split() for line in lines if line.startswith(b'AA90 attach '))
    frame=next(line.split() for line in lines if line.startswith(b'AA90 frame '))
    hi=bins[4][0]['t']
    lo=bins[1][0]['t']
    segment=[r for t,r in records.items() if lo<=t<=hi]
    assert all(0<b[0]-a[0]<6 and b[4]>a[4] for a,b in pairwise(segment))
    f,l=segment[0],segment[-1]
    assert f[2]==29 and l[2]==60 and l[1]>f[1]
    spacing=next(list(map(float,s.split()[1:])) for s in lines if s.startswith(b'spacing92 ')
                 and round(float(s.split()[1]),2)==hi)
    assert spacing[1:3]==[1,0] and spacing[4]==bins[4][0]['video']
    events=[(i,r['bt']-r['bt_out']) for i,r in enumerate(out) if r['bt']!=r['bt_out']]
    assert events==[(110,2),(245,5)]
    assert all(r['device']==r['bt_out'] for r in out)
    span=l[0]-f[0]
    return dict(first_frame_after_attach_s=round(float(frame[3])-float(attach[3]),3),
                polls=len(out)*20,bt=sum(r['bt'] for r in out),bt_out=sum(r['bt_out'] for r in out),
                bt_only_at_edges=events,perfect_pairing=not bool(events),ce=sum(r['ce'] for r in out),
                first_output_bin_s=[round(bins[1][0][k]-start,3) for k in ('begin','end')],
                pause_polls=len(bins[2])*20,phone=dict(Counter(r['e'] for r in phone)),
                guidance_observed=False,span_s=round(span,3),ce_rate=round((l[1]-f[1])/32768/span,5),
                host_process_cpu_s=round(l[8]-f[8],3),touch_delta=int(l[2]-f[2]),lcd_delta=int(l[4]-f[4]),
                lcd_min_per_interval=int(min(b[4]-a[4] for a,b in pairwise(segment))),
                intervals=len(segment)-1,session_peak_picture_ms=spacing[5],session_peak_lcd_ms=spacing[8])


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
