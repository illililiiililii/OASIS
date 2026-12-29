"""Reconcile the one local playback, intentional pause and resume. Counters only."""
from collections import Counter
from itertools import pairwise, groupby
import json

from check92_pair import ledger, WORK, ROOT
from oasis75_route import evidence


def verify_counts(row):
    assert row['n']==20
    b,c,d,bd,cd,bcd=[row[k] for k in ('bt','ce','device','bt_out','ce_out','both_out')]
    assert all(type(n) is int and 0<=n<=20 for n in (b,c,d,bd,cd,bcd))
    assert max(0,b+d-20)<=bd<=min(b,d) and max(0,c+d-20)<=cd<=min(c,d)
    assert max(0,bd+cd-d)<=bcd<=min(bd,cd)
    assert 1<=row['end']-row['begin']<2


def verify(row):
    verify_counts(row)
    assert row['ce']==0 and (row['bt_out']>0 or row['bt']==row['device']==0)


def report(trial='original'):
    assert trial in ('original','rejoin')
    retry=trial=='rejoin'
    output,mobile,track=(5,3,15) if retry else (2,2,14)
    bins=list(map(json.loads,(WORK/f'outputs{output}.out').read_bytes().splitlines()))
    phone=list(map(json.loads,(ROOT/f'meter10-{mobile}.out').read_bytes().splitlines()))
    trigger=json.loads((WORK/f'trigger{track}.out').read_text(encoding='utf-8'))
    start=trigger['start']/1000
    assert 0<trigger['answer']/1000-start<2
    assert (len(bins),len(phone))==((197,152) if retry else (307,180))
    unpaired=[]
    for i,row in enumerate(bins):
        verify_counts(row)
        try:
            verify(row)
        except AssertionError:
            if not retry:
                raise
            unpaired.append((i,row['bt'],row['ce'],row['device'],row['bt_out']))
    assert all(0<=b['begin']-a['end']<.05 for a,b in pairwise(bins))
    assert all(0<b['wall']-a['wall']<2 for a,b in pairwise(phone))
    gap={}
    if retry:
        failed=list(map(json.loads,(WORK/'outputs4.out').read_bytes().splitlines()))
        assert len(failed)==29 and failed[0]['begin']<start<failed[-1]['end']<bins[0]['begin']
        for row in failed:
            verify(row)
            assert not row['bt_out']
        assert (WORK/'outputs4.err').read_bytes().strip().endswith(b'Protected: protected output')
        # Negative observation, not a passing repeat of the original trial.
        assert unpaired==[(189,2,0,0,0)]
        gap=dict(strict_output_passed=False,failed_bin=189,
                 failed_bin_after_start_s=round(bins[189]['begin']-start,3),
                 sink_only_polls=2,interrupted='protected',quiet_polls=len(failed)*20,
                 missing_after_start_s=[round(t-start,3) for t in (failed[-1]['end'],bins[0]['begin'])])
    else:
        assert bins[0]['begin']<start
    assert max(start,bins[0]['begin'])<phone[0]['wall']<phone[-1]['wall']<bins[-1]['end']
    assert all(r['android']['music_route']==['a2dp'] and r['e']==evidence(r) and
               r['streams']==1 and r['boundary']==(5 if retry else 2) and r['auth']==1 and
               r['closed']==r['released']==r['android']['players']['guidance']==0 for r in phone)
    data=ledger(10)
    lo,hi=bins[0]['t'],bins[-1]['t']
    stamps={}
    video={}
    stamp=None
    for line in (ROOT/'live10.out').read_bytes().splitlines():
        if line.startswith(b'spacing92 ') and len(line.split())==11:
            stamp=list(map(float,line.split()[1:]))
        elif line.startswith(b'video92 ') and len(line.split())==8:
            _,t,opened,closed,count,rejected,_,_=line.split()
            t=float(t)
            if lo<=t<=hi:
                assert stamp is not None and abs(t-stamp[0])<=.00551
                assert opened==b'1' and closed==rejected==b'0'
                stamps[t]=stamp
                video[t]=int(count)
            stamp=None
    selected=[v for t,v in data.items() if lo<=t<=hi]
    intervals=[round(b[0]-a[0],3) for a,b in pairwise(selected)]
    assert min(intervals)>0 and max(intervals)<6
    for r in selected:
        assert r[9:]==[1,1,1,0,0,183040,0,68,0]
    for r in bins+phone:
        t=r['t']
        assert data[t][2]==r['touch'] and data[t][4]==r['lcd']
        assert video[t]==r.get('video',r.get('pc_video'))
        assert 0<=video[t]-stamps[t][4]<=1
        if 'pictures' in r:
            assert r['pictures']==stamps[t][4]
    assert all(b[1]>a[1] and b[4]>a[4] and stamps[b[0]][4]>stamps[a[0]][4]
               for a,b in pairwise(selected))
    def phase(group):
        a,z=group[0],group[-1]
        u,v=data[a['t']],data[z['t']]
        dt=v[0]-u[0]
        device=[r for r in phone if a['begin']<=r['wall']<z['end']]
        counts=Counter(r['e'] for r in device)
        return dict(start_s=round(a['begin']-start,3),end_s=round(z['end']-start,3),
                    bins=len(group),polls=len(group)*20,phone=dict(counts),
                    sink=sum(r['bt'] for r in group),endpoint=sum(r['device'] for r in group),
                    paired=sum(r['bt_out'] for r in group),ce=sum(r['ce'] for r in group),
                    min_paired=min(r['bt_out'] for r in group),
                    desktop_s=round(dt,3),touch=[a['touch'],z['touch']],
                    guest=round((v[1]-u[1])/32768/dt,4),cpu_pct=round(100*(v[8]-u[8])/dt,2),
                    video=z['video']-a['video'],unique_lcd=z['lcd']-a['lcd'],
                    lcd_per_s=round((z['lcd']-a['lcd'])/dt,3),
                    longest_video_gap_to_date_ms=stamps[z['t']][5])
    groups=[(k,list(g)) for k,g in groupby(bins,lambda r:r['bt_out']>0)]
    keys=('play','pause','resume','after')
    if not retry:
        keys=('before',*keys)
    assert [k for k,_ in groups]==[label in ('play','resume') for label in keys]
    phases=dict(zip(keys,[phase(g) for _,g in groups],strict=True))
    assert sum(sum(g['phone'].values()) for g in phases.values())==len(phone)
    states=[k for k,g in groupby(phone,lambda r:r['e'])]
    assert states==(['concurrent','inactive','concurrent','quiet','inactive'] if retry else
                    ['concurrent','inactive','quiet','concurrent','quiet','inactive'])
    return dict(**gap,max_counter_interval_s=max(intervals),phone_evidence=dict(Counter(r['e'] for r in phone)),
                windows_poll_count=len(bins)*20,phases=phases)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    import sys
    print(json.dumps(report(*sys.argv[1:]),allow_nan=False,indent=2))
