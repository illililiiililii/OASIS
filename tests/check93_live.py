"""PC52 Samsung AA observation. Read only existing numeric counters; never initiate playback."""
from collections import Counter
from itertools import groupby,pairwise
import json
from check92_output_report import verify,verify_counts
from check92_pair import ledger,ROOT,WORK
from oasis75_route import evidence


def report():
    if not __debug__:
        raise ValueError('checks required')
    data=list(map(json.loads,(WORK/'outputs7.out').read_bytes().splitlines()))
    phone=list(map(json.loads,(ROOT/'meter14-1.out').read_bytes().splitlines()))
    assert (len(data),len(phone))==(335,206)
    assert not (WORK/'outputs7.err').stat().st_size and not (ROOT/'meter14-1.err').stat().st_size
    trigger=json.loads((WORK/'trigger17.out').read_bytes())['start']/1000
    assert all(0<=b['begin']-a['end']<.05 for a,b in pairwise(data))
    assert all(0<b['wall']-a['wall']<2 for a,b in pairwise(phone))
    source=ledger(14)
    failed=[]
    for i,r in enumerate(data):
        verify_counts(r)
        try:
            verify(r)
        except AssertionError:
            failed.append(i)
        assert r['ce']==0 and r['device']==r['bt_out']
        row=source[r['t']]
        assert row[9:14]==[1,1,1,0,0] and (row[2],row[4])==(r['touch'],r['lcd'])
        assert row[14:]==[0,0,2,0]
    assert failed==[61] and data[61]['bt']==1 and data[61]['device']==0
    bins=[list(g) for _,g in groupby(data,lambda r:bool(r['bt_out']))]
    assert [len(g) for g in bins]==[62,72,19,116,66]
    unmatched=[(i,r['bt']-r['bt_out']) for i,r in enumerate(data) if r['bt']!=r['bt_out']]
    assert unmatched==[(61,1),(133,1),(153,1),(268,3)]
    assert all(r['android']['music_route']==['a2dp'] and not r['android']['players']['guidance']
               and r['boundary']==2 and r['auth']==1 and r['released']==r['closed']==0
               and r['e']==evidence(r) for r in phone)
    pause=[r for r in phone if bins[2][2]['begin']<=r['wall']<=bins[2][-3]['end']]
    assert pause and all(r['e']=='inactive' for r in pause)
    for i in 1,3:
        assert any(r['e']=='concurrent' and bins[i][0]['end']<r['wall']<bins[i][-1]['begin'] for r in phone)
    lines=(ROOT/'live14.out').read_bytes().splitlines()
    assert lines[0].startswith(b'seed ready bt-status ')
    def first(name):
        return float(next(s.split()[3] for s in lines if s.startswith(b'AA90 '+name+b' ')))
    start=first(b'attach')
    low,high=bins[1][0]['t'],bins[4][0]['t']
    x=[r for t,r in source.items() if low<=t<=high]
    assert len(x)==43 and all(0<b[0]-a[0]<6 and b[4]>a[4] for a,b in pairwise(x))
    spacing=next(list(map(float,s.split()[1:])) for s in lines if s.startswith(b'spacing92 ')
                 and round(float(s.split()[1]),2)==high)
    assert spacing[1:3]==[1,0] and spacing[4]==727
    a,b=x[0],x[-1]
    duration=round(b[0]-a[0],3)
    assert a[2]==30 and b[2]==62 and b[1]>a[1]
    return dict(profile=52,driver='carry93',peer='phone',mode='external BT',auth_s=round(first(b'auth')-start,3),
                frame_s=round(first(b'frame')-start,3),phone=Counter(r['e'] for r in phone),
                samples=len(data)*20,bt=sum(r['bt'] for r in data),bt_out=sum(r['bt_out'] for r in data),
                bt_only=unmatched,perfect_pairing=False,strict_failed_bins=failed,
                output_start_s=[round(bins[1][0][k]-trigger,3) for k in ('begin','end')],
                paused_silent_samples=len(bins[2])*20,ce_output_samples=0,guidance_observed=False,
                interval_s=duration,intervals=len(x)-1,ce_rate=round((b[1]-a[1])/32768/duration,5),
                cpu_s=round(b[8]-a[8],3),lcd_delta=int(b[4]-a[4]),lcd_min=int(min(q[4]-p[4] for p,q in pairwise(x))),
                touch_delta=int(b[2]-a[2]),session_peak_picture_ms=spacing[5],session_peak_lcd_ms=spacing[8])


if __name__=='__main__':
    print(json.dumps(report(),allow_nan=False,indent=2))
