"""Verify BT music and USB guidance on PC52, retaining missed or unmatched observations."""
from itertools import groupby,pairwise
import json

from check94_period_report import calculate,NAMES
from check94_usage import calculate as usage
from check94_session import WORK,ROOT,ledger,evidence,verify_counts


def read(folder,stem):
    src=folder/stem
    assert src.with_suffix('.err').stat().st_size==0
    return list(map(json.loads,src.with_suffix('.out').read_bytes().splitlines()))


def totals(rows):
    return {k:sum(r[k]for r in rows)for k in NAMES}


def report():
    if not __debug__:
        raise ValueError('assertions required')
    live=(ROOT/'live16.out').read_bytes().splitlines()
    assert live[1]==b'prompt94 retry'
    last=next(i for i,x in enumerate(live) if x.startswith(b'live90 3664.02 '))
    live=live[:last+1]
    assert live.count(b'phone92 claimed')==live.count(b'A2DP91 open')==1
    assert [r for r in live if r.startswith(b'A2DP91 ')]==[b'A2DP91 closed',b'A2DP91 open']
    assert live.index(b'A2DP91 open')<live.index(b'AA90 attach 23653034 160.613')
    events=[s.split()[1] for s in live if s.startswith(b'AA90 ')]
    assert events.count(b'auth')==events.count(b'frame')==1
    assert not any(k.startswith((b'guide-',b'end-',b'cleanup',b'release')) for k in events)
    assert events[-8:]==[b'focus-granted']*7+[b'focus-release']
    assert [r.split()[1] for r in live if r.startswith(b'next-screen-ms ')][-2:]==[b'747',b'140']
    data=ledger(16)
    phone=read(ROOT,'meter16-2')
    windows=read(WORK,'windowStudy4')
    audio=read(WORK,'outputs14')
    header,*rows=read(WORK,'periods3')
    assert (len(phone),len(windows),len(audio),len(rows))==(200,201,228,1097)
    assert all(r['android']['music_route']==['a2dp'] and r['e']==evidence(r)
               and r['boundary']==2 and r['auth']==1 and r['released']==r['closed']==0 for r in phone)
    assert [r['android']['players']['guidance']for r in phone]==[0]*len(phone)
    groups=[(k,len(list(g)))for k,g in groupby(phone,lambda r:r['e'])]
    assert groups==[('inactive',22),('quiet',1),('concurrent',89),('inactive',40),('quiet',1),('concurrent',47)]
    assert [(k,len(list(g)))for k,g in groupby(phone,lambda r:r['android']['focus']['media_focus'])]==[
        (0,22),(1,90),(0,40),(1,48)]
    assert phone[112]['android']['players']['media']==1 and phone[113]['android']['players']['started']==0
    for r in audio:
        verify_counts(r)
        assert (r['touch'],r['lcd'])==(data[r['t']][2],data[r['t']][4])
    assert all(0<=y['begin']-x['end']<.05 for x,y in pairwise(audio))
    fast=calculate(header,rows,data)
    assert fast['totals']==dict(bt=14676,ce=242,device=14759,bt_out=14664,ce_out=95,both_out=0)
    batches=[(k,list(g))for k,g in groupby(rows,lambda r:(r['bt']>0,r['ce']>0))]
    assert [(k,len(g)) for k,g in batches]==[
        ((False,False),139),((True,False),488),((False,False),13),((False,True),2),
        ((False,False),1),((False,True),15),((False,False),191),((True,False),248)]
    first=batches[1][1]
    guide=batches[3][1]+batches[5][1]
    resumed=batches[7][1]
    tap=json.loads((WORK/'tap16-44.out').read_bytes())
    assert guide[-1]['end']<tap['start']/1000<tap['answer']/1000<resumed[0]['begin']
    assert first[-1]['end']-first[0]['begin']>104
    assert [k for k,_ in groupby(audio,lambda r:r['touch'])]==[31,44,47]
    assert all(r['touch']==44 for r in guide)
    assert data[3508.42][14:]==[0,0,2,0] and data[3513.44][14:]==[191360,0,71,0]
    assert all(r[14:]==[216320,0,80,0] and r[9:14]==[1,1,1,0,0]
               for t,r in data.items() if 3518.45<=t<=3664.02)
    selected=[s for s in rows if 3403.11<=s['t']<=3503.39]
    start,end=data[3403.11],data[3503.39]
    dt=end[0]-start[0]
    assert round(dt,2)==100.28 and end[4]-start[4]==398
    assert selected[-1]['video']-selected[0]['video']==398
    spacing=[list(map(float,r.split()[1:]))for r in live if r.startswith(b'spacing92 ')]
    a=[r for r in spacing if 3403<=r[0]<=3654]
    assert len(a)>45 and all(r[1:3]==[1,0] and r[5]==4103.469 and r[8]==3483.97 for r in a)
    assert all(0<y[0]-x[0]<6 and x[4]<y[4] and x[7]<y[7] for x,y in pairwise(a))
    return dict(profile='PC52 retry94',release_count=0,manual_play=True,android_intervals=groups,
                guidance_player_seen=False,auto_resume_observed=False,guide_dma_bytes=216320,
                host_blocks=80,output_errors=0,periods=fast,normal=totals(audio),music_before=totals(first),
                music_after=totals(resumed),guidance=totals(guide),windows=usage(windows,data),
                seconds_before_manual_press=round(tap['start']/1000-guide[-1]['end'],3),
                music_observation_s=round(first[-1]['end']-first[0]['begin'],3),
                ms_from_press_to_first_bt_batch=round(1000*resumed[0]['begin']-tap['start'],2),
                music_guest_window=dict(host_s=round(dt,3),speed=round((end[1]-start[1])/32768/dt,5),
                                        lcd=398,decoded=398,picture_epoch_max_ms=4103.469,lcd_epoch_max_ms=3483.97),
                next_lcd_after_touch_ms=[747,140])


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
