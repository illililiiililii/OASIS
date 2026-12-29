"""Failed second hourly prompt, followed by a new, independently authenticated desktop."""
from itertools import pairwise,groupby
import json

from check95_hour import calculate,usage,WORK,ROOT,ledger,evidence,verify_counts,totals


def interrupted(folder,name):
    base=folder/name
    error=base.with_suffix('.err').read_bytes().splitlines()
    if name.startswith('meter'):
        assert error==[b'Stopped. Check AA projection, BT receiver, live counters and port 5056.']
    else:
        assert error[0]==b'Traceback (most recent call last):'
        assert error[-1]==b'ValueError: no active BT session'
        assert b'oasis91_meter.py' in error[-3] and b'active' in error[-3]
    return list(map(json.loads,base.with_suffix('.out').read_bytes().splitlines()))


def restart():
    lines=(ROOT/'live17.out').read_bytes().splitlines()
    lines=lines[:next(i for i,r in enumerate(lines) if r.startswith(b'live90 190.73 '))+1]
    assert lines[:2]==[b'seed ready bt-status 342569 0',b'prompt94 navi']
    assert lines.count(b'phone92 claimed')==lines.count(b'A2DP91 open')==1
    assert lines.index(b'phone92 claimed')<lines.index(b'A2DP91 open')<lines.index(b'navigation ready')
    raw=[r.split() for r in lines if r.startswith(b'AA90 ')]
    fields=[r[1] for r in raw]
    assert all(key not in fields for key in (b'cleanup',b'release',b'version-failed',b'rejected',b'usb'))
    keys=(b'attach',b'tls',b'request',b'bt',b'external',b'auth',b'frame')
    assert [k for k in fields if k in keys]==list(keys)
    times={r[1].decode('ascii'):float(r[3])for r in raw if r[1] in keys}
    assert sorted(times.values())==list(times.values())
    source=ledger(17)
    assert source[140.58][9]==0 and source[145.6][9]==1
    assert source[160.63][2]==13 and source[165.64][2]==27
    assert source[190.73][9:14]==[1,1,1,0,0] and source[190.73][4]==130
    assert [int(r.split()[1])for r in lines if r.startswith(b'next-screen-ms ')]==[82,37]
    assert b'video92 190.73 1 0 85 0 67.98 440.86' in lines and b'pictures91 190.73 83 0' in lines
    return dict(profile='bt-navi95',new_desktop=True,navigation_interval_s=[140.58,145.6],
                at_s=times,attach_to_frame_s=round(times['frame']-times['attach'],3),until_s=190.73,
                decoded=85,submitted=83,lcd=130,auth=1,release=0)


def report():
    if not __debug__:
        raise ValueError('validation required')
    live=(ROOT/'live16.out').read_bytes().splitlines()
    assert live[1]==b'prompt94 retry' and live[-1]==b'user power off volatile'
    assert live.count(b'phone92 claimed')==1 and live.count(b'A2DP91 open')==2
    events=[r.split()for r in live if r.startswith(b'AA90 ')]
    for key in (b'attach',b'auth',b'frame',b'guide-6',b'release'):
        assert sum(r[1]==key for r in events)==1
    terminal=events[-5:]
    assert [r[1]for r in terminal]==[b'focus-granted',b'guide-6',b'end-D',b'cleanup',b'release']
    assert [float(r[3])for r in terminal]==[7107.428,7111.444,7111.444,7111.445,7111.446]
    assert next(r for r in reversed(live) if r.startswith(b'next-screen-ms '))==b'next-screen-ms 36'
    data=ledger(16)
    assert data[7103.3][9:]==[1,1,1,0,0,216320,0,80,0]
    assert data[7108.31][9:]==[1,1,1,0,0,224640,0,83,0]
    assert all(r[9:]==[1,1,1,1,0,374400,0,137,0] for k,r in data.items() if k>=7113.33)
    assert data[7158.45][2]==69 and data[7113.33][4]>data[7108.31][4]
    windows=interrupted(WORK,'windowStudy7')
    phone=interrupted(ROOT,'meter16-5')
    normal=interrupted(WORK,'outputs17')
    header,*rows=interrupted(WORK,'periods4')
    assert (len(windows),len(phone),len(normal),len(rows))==(129,112,142,657)
    for r in normal:
        verify_counts(r)
        assert (r['touch'],r['lcd'])==(data[r['t']][2],data[r['t']][4])
    assert all(r['android']['music_route']==['a2dp'] and r['e']==evidence(r)
               and r['boundary']==3 and r['auth']==1 and r['released']==r['closed']==0 for r in phone)
    assert all(0<b['wall']-a['wall']<2 for a,b in pairwise(phone))
    assert [(k,len(list(g))) for k,g in groupby(phone,lambda r:r['e'])]==[
        ('inactive',16),('quiet',1),('concurrent',91),('inactive',4)]
    assert [i for i,r in enumerate(phone) if r['android']['players']['guidance']]==[108]
    assert [r['android']['focus']['media_focus']for r in phone]==[0]*16+[1]*92+[0]*4
    assert phone[108]['android']['players']==dict(media=0,guidance=1,started=1)
    fast=calculate(header,rows,data)
    assert fast['totals']==dict(bt=9595,ce=176,device=9656,bt_out=9586,ce_out=70,both_out=0)
    batches=[(k,list(g)) for k,g in groupby(rows,lambda r:(r['bt']>0,r['ce']>0))]
    assert [(k,len(g))for k,g in batches]==[
        ((False,False),156),((True,False),480),((False,False),9),((False,True),12)]
    music=batches[1][1]
    guide=batches[3][1]
    assert music[-1]['end']<phone[108]['wall']<guide[0]['begin']
    assert [k for k,_ in groupby(music,lambda r:r['touch'])]==[60,69]
    assert all(r['touch']==69 for r in guide)
    timeline=[r for t,r in data.items() if 7003<=t<=7103.3]
    assert all(0<b[0]-a[0]<6 and b[4]>a[4] for a,b in pairwise(timeline))
    a,b=timeline[0],timeline[-1]
    span=b[0]-a[0]
    assert a[2]==60 and b[2]==69 and b[4]-a[4]==461
    return dict(profile='bt-retry94',interrupted_probes=4,live_release=True,
                reason='guide-6 / end-D',guide_complete=False,guide_dma_bytes=374400-216320,
                blocks=137-80,errors=0,android_guidance_samples=1,focus_to_failure_s=4.016,
                periods=fast,normal=totals(normal),music=totals(music),guide=totals(guide),
                window=usage(windows,data),music_only=dict(seconds=round(span,2),lcd=461,
                rate=round((b[1]-a[1])/32768/span,5),lcd_hz=round(461/span,3),
                next_screen_ms=36,touch=[60,69]),reconnected=restart())


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
