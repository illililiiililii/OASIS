"""Real AA guidance boundary, including the rejected session and its successor."""
from datetime import datetime,timezone,timedelta
from itertools import groupby,pairwise
import json
from check94_period_report import calculate
from check94_usage import calculate as cpu
from check94_session import WORK,ROOT,ledger,evidence,verify_counts


def read(folder,stem):
    path=folder/stem
    error=path.with_suffix('.err').read_bytes().splitlines()
    if folder==ROOT:
        assert error==[b'Stopped. Check AA projection, BT receiver, live counters and port 5056.']
    else:
        assert error[-1]==b'ValueError: no active BT session' and b'oasis91_meter.py' in error[-3]
    return list(map(json.loads,path.with_suffix('.out').read_bytes().splitlines()))


def report():
    if not __debug__:
        raise ValueError('checks required')
    live=(ROOT/'live15.out').read_bytes().splitlines()
    assert live[1]==b'prompt94 pressure' and live[-1]==b'user power off volatile'
    events=[s.split() for s in live if s.startswith(b'AA90 ')][-5:]
    assert [r[1] for r in events]==[b'focus-granted',b'guide-6',b'end-D',b'cleanup',b'release']
    host=round(float(events[1][3])-float(events[0][3]),3)
    ticks=int(events[1][2])-int(events[0][2])
    data=ledger(15)
    assert host==5.033 and ticks==37852
    assert data[3427.95][13:]==[0,0,0,2,0] and data[3432.98][13:]==[0,74880,0,29,0]
    assert data[3437.98][9:]==[1,1,1,1,0,183040,0,68,0]
    assert all(r[2]==60 and r[9:]==data[3437.98][9:] for t,r in data.items() if t>=3437.98)
    assert [s.split()[2:] for s in live if s.startswith(b'pictures91 ')][-1]==[b'14574',b'1']
    phone=read(ROOT,'meter15-4')
    audio=read(WORK,'outputs12')
    header,*rows=read(WORK,'periods2')
    win=read(WORK,'windowStudy2')
    assert (len(phone),len(audio),len(rows),len(win))==(120,185,596,48)
    assert all(r['android']['music_route']==['a2dp'] and r['e']==evidence(r)
               and r['boundary']==r['auth']==1 and r['released']==r['closed']==0 for r in phone)
    assert [(k,len(list(g)))for k,g in groupby(phone,lambda r:(r['e'],r['android']['players']['guidance']))]==[
        (('inactive',0),83),(('quiet',0),1),(('concurrent',0),31),(('inactive',1),1),(('inactive',0),4)]
    guide=phone[115]
    stamp=datetime.fromtimestamp(guide['wall'],tz=timezone(timedelta(hours=9)))
    assert (stamp.hour,stamp.minute,stamp.second)==(6,0,2)
    assert guide['android']['players']==dict(started=1,media=0,guidance=1)
    for r in audio:
        verify_counts(r)
        assert (r['touch'],r['lcd'])==(data[r['t']][2],data[r['t']][4])
        assert data[r['t']][9:14]==[1,1,1,0,0]
    assert all(0<=b['begin']-a['end']<.05 for a,b in pairwise(audio))
    assert max(x['end'] for x in rows if x['bt'])<guide['wall']<min(x['begin'] for x in rows if x['ce'])
    fast=calculate(header,rows,data)
    normal={k:sum(r[k] for r in audio) for k in fast['totals']}
    assert normal==dict(bt=713,ce=27,device=723,bt_out=711,ce_out=12,both_out=0)
    assert fast['totals']==dict(bt=3429,ce=197,device=3502,bt_out=3421,ce_out=81,both_out=0)
    fresh=(ROOT/'live16.out').read_bytes().splitlines()
    assert fresh[0]==b'seed ready bt-status 342567 0' and fresh[1]==b'prompt94 retry'
    fresh=fresh[:fresh.index(next(x for x in fresh if x.startswith(b'live90 190.72 ')))+1]
    assert fresh.count(b'phone92 claimed')==fresh.count(b'A2DP91 open')==1
    def at(kind):
        r,=[x for x in fresh if x.startswith(b'AA90 '+kind+b' ')]
        return float(r.split()[3])
    start=at(b'attach')
    assert ledger(16)[190.72][9:]==[1,1,1,0,0,0,0,2,0]
    return dict(released=True,complete=False,reason='guide-6',profile='pressure94',
                guide_phone_kst=stamp.isoformat(timespec='milliseconds'),host_s=host,guest_ticks=ticks,
                guest_s=round(ticks/32768,5),dma_bytes_at_first_sample_after_release=183040,host_blocks=68,
                final_picture_count=14574,early_stop_all_probes=True,counts_50ms=normal,periods=fast,
                cpu=cpu(win,data),successor='retry94',reattach='manual software',
                auth_after_s=round(at(b'auth')-start,3),first_frame_s=round(at(b'frame')-start,3))


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
