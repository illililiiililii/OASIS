"""Preserve guest and Tk failures separately across the PC52 recovery."""
from collections import Counter
from itertools import pairwise,groupby
import json

from check92_output_report import verify,verify_counts
from check92_pair import ledger,ROOT,WORK
from oasis75_route import evidence


def intervals(lines):
    reports=[(float(s.split()[1]),int(s.split()[2]),i) for i,s in enumerate(lines)
             if s.startswith(b'display90 ')]
    for a,b in pairwise(reports):
        guest=[s.split() for s in lines[a[2]:b[2]] if s.startswith(b'live90 ')]
        if b[0]-a[0]>18 and len(guest)>1:
            yield dict(previous=a[0],end=b[0],seconds=round(b[0]-a[0],3),ui_count=b[1],
                       guest_rows=len(guest),lcd_delta=int(guest[-1][5])-int(guest[0][5]),
                       touch=[int(r[3]) for r in (guest[0],guest[-1])])


def report():
    if not __debug__:
        raise ValueError('checks required')
    def read(folder,stem):
        assert not (folder/(stem+'.err')).stat().st_size
        return list(map(json.loads,(folder/(stem+'.out')).read_bytes().splitlines()))
    old=(ROOT/'live14.out').read_bytes().splitlines()
    assert old[-1]==b'user power off volatile'
    tail=[s.split() for s in old if s.startswith(b'AA90 ')][-5:]
    assert [r[1] for r in tail[-4:]]==[b'guide-6',b'end-D',b'cleanup',b'release']
    assert tail[0][1]==b'focus-granted'
    assert ledger(14)[3132.87][9:]==[1,1,1,1,0,149760,0,56,0]
    lines=(ROOT/'live15.out').read_bytes().splitlines()
    assert lines[0].startswith(b'seed ready bt-status ') and lines[1]==b'prompt94 pressure'
    lines=lines[:next(i for i,s in enumerate(lines) if s.startswith(b'live90 426.65 '))+1]
    assert lines.count(b'phone92 claimed')==lines.count(b'A2DP91 open')==1
    assert lines.index(b'sink92 checking')<lines.index(b'sink92 recovered')
    def when(key):
        item,=[s for s in lines if s.startswith(b'AA90 '+key+b' ')]
        return float(item.split()[3])
    start=when(b'attach')
    data=read(WORK,'outputs9')
    phone=read(ROOT,'meter15-1')
    assert (len(data),len(phone))==(224,169)
    assert all(0<=b['begin']-a['end']<.05 for a,b in pairwise(data))
    assert all(0<b['wall']-a['wall']<2 for a,b in pairwise(phone))
    assert all(r['android']['music_route']==['a2dp'] and not r['android']['players']['guidance']
               and r['boundary']==1 and r['auth']==1 and r['released']==r['closed']==0
               and r['e']==evidence(r) for r in phone)
    assert [(k,len(list(g))) for k,g in groupby(phone,lambda r:r['e'])]==[
        ('inactive',33),('quiet',5),('concurrent',109),('inactive',22)]
    assert [len(list(g)) for _,g in groupby(data,lambda r:bool(r['bt_out']))]==[55,124,45]
    source=ledger(15)
    for r in data:
        verify_counts(r)
        verify(r)
        row=source[r['t']]
        assert row[9:]==[1,1,1,0,0,0,0,2,0] and (row[2],row[4])==(r['touch'],r['lcd'])
        assert r['ce']==0 and r['device']==r['bt_out']
    unmatched=[(i,r['bt']-r['bt_out']) for i,r in enumerate(data) if r['bt']!=r['bt_out']]
    assert unmatched==[(55,1),(178,1)]
    begin,end=data[55]['begin'],data[178]['end']
    tap=json.loads((WORK/'tap15-39.out').read_bytes())
    assert begin<tap['start']/1000<tap['answer']/1000<end
    rows=[r for t,r in source.items() if 255.96<=t<=376.47]
    assert all(0<b[0]-a[0]<6 and b[4]>a[4] for a,b in pairwise(rows))
    a,b=rows[0],rows[-1]
    assert a[2]==29 and b[2]==39 and source[381.47][2]==41
    spacing=next(list(map(float,s.split()[1:])) for s in lines if s.startswith(b'spacing92 376.466 '))
    assert spacing[1:3]==[1,0]
    gap,=[s for s in intervals(lines) if 256<s['previous']<386]
    assert gap['seconds']==60.5 and gap['ui_count']==3 and gap['guest_rows']==12
    return dict(previous='carry93',cause='guide-6',to_rejection_s=round(float(tail[1][3])-float(tail[0][3]),3),
                current='pressure94',auth_s=round(when(b'auth')-start,3),frame_s=round(when(b'frame')-start,3),
                started_at_tap_unknown=True,phone=Counter(r['e'] for r in phone),guide_seen=False,
                bt=sum(r['bt'] for r in data),bt_out=sum(r['bt_out'] for r in data),bt_only=unmatched,
                output_window_s=round(end-begin,3),paused_silent_samples=45*20,guest_span_s=round(b[0]-a[0],3),
                guest_rate=round((b[1]-a[1])/32768/(b[0]-a[0]),5),guest_lcd_delta=int(b[4]-a[4]),
                session_max_picture_ms=spacing[5],session_max_lcd_ms=spacing[8],display_gap=gap,
                old_longest_display_interval=max(intervals((ROOT/'live10.out').read_bytes().splitlines()),key=lambda x:x['seconds']),
                end_to_end_verified=False)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
