"""Reconcile the one local playback, intentional pause and resume. Counters only."""
from collections import Counter
from itertools import pairwise, groupby
import json

from check92_pair import ledger, WORK, ROOT
from oasis75_route import evidence


def verify(row):
    assert row['n']==20
    b,c,d,bd,cd,bcd=[row[k] for k in ('bt','ce','device','bt_out','ce_out','both_out')]
    assert all(type(n) is int and 0<=n<=20 for n in (b,c,d,bd,cd,bcd))
    assert max(0,b+d-20)<=bd<=min(b,d) and max(0,c+d-20)<=cd<=min(c,d)
    assert max(0,bd+cd-d)<=bcd<=min(bd,cd)
    assert c==0 and (bd>0 or b==d==0)
    assert 1<=row['end']-row['begin']<2


def report():
    bins=list(map(json.loads,(WORK/'outputs2.out').read_bytes().splitlines()))
    phone=list(map(json.loads,(ROOT/'meter10-2.out').read_bytes().splitlines()))
    trigger=json.loads((WORK/'trigger14.out').read_text(encoding='utf-8'))
    start=trigger['start']/1000
    assert 0<trigger['answer']/1000-start<2
    assert len(bins)==307 and len(phone)==180
    for row in bins:
        verify(row)
    assert all(0<=b['begin']-a['end']<.05 for a,b in pairwise(bins))
    assert all(0<b['wall']-a['wall']<2 for a,b in pairwise(phone))
    assert bins[0]['begin']<start<phone[0]['wall']<phone[-1]['wall']<bins[-1]['end']
    assert all(r['android']['music_route']==['a2dp'] and r['e']==evidence(r) and
               r['streams']==1 and r['boundary']==2 and r['auth']==1 and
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
    assert [k for k,_ in groups]==[False,True,False,True,False]
    phases=dict(zip(('before','play','pause','resume','after'),[phase(g) for _,g in groups],strict=True))
    assert sum(sum(g['phone'].values()) for g in phases.values())==len(phone)
    assert [k for k,g in groupby(phone,lambda r:r['e'])]==[
        'concurrent','inactive','quiet','concurrent','quiet','inactive']
    return dict(max_counter_interval_s=max(intervals),phone_evidence=dict(Counter(r['e'] for r in phone)),
                windows_poll_count=len(bins)*20,phases=phases)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    print(json.dumps(report(),allow_nan=False,indent=2))
