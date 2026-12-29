"""Distinguish a real phone run, an unfinished display interval and two synthetic trials."""
from itertools import groupby,pairwise
import json

from check94_session import WORK,ROOT,evidence,ledger,verify,intervals
from check94_usage import calculate


def read(base,name):
    assert not (base/(name+'.err')).stat().st_size
    return list(map(json.loads,(base/(name+'.out')).read_bytes().splitlines()))


def report():
    if not __debug__:
        raise ValueError('checks required')
    lines=(ROOT/'live16.out').read_bytes().splitlines()
    assert lines[1]==b'prompt94 retry'
    stop=lines.index(next(s for s in lines if s.startswith(b'live90 637.52 ')))
    lines=lines[:stop+1]
    assert sum(x.startswith(b'AA90 auth ') for x in lines)==1
    assert not any(x.startswith((b'AA90 release ',b'AA90 end-')) for x in lines)
    source=ledger(16)
    phone=read(ROOT,'meter16-1')
    ears=read(WORK,'outputs13')
    cpu=read(WORK,'windowStudy3')
    assert (len(phone),len(ears),len(cpu))==(163,322,266)
    assert all(r['android']['music_route']==['a2dp'] and r['e']==evidence(r) and
               r['boundary']==2 and r['auth']==1 and r['released']==r['closed']==0 and
               r['streams']==1 and not r['android']['players']['guidance'] for r in phone)
    assert [(k,len(list(g)))for k,g in groupby(phone,lambda x:x['e'])]==[
        ('inactive',13),('quiet',4),('concurrent',56),('quiet',1),('inactive',89)]
    assert all(0<b['wall']-a['wall']<2 for a,b in pairwise(phone))
    tap=json.loads((WORK/'tap16-28.out').read_bytes())
    assert phone[0]['wall']<tap['start']/1000<tap['answer']/1000<ears[115]['begin']
    for row in ears:
        verify(row)
        g=source[row['t']]
        assert (g[2],g[4])==(row['touch'],row['lcd'])
        assert g[9:]==[1,1,1,0,0,0,0,2,0] and row['device']==row['bt_out']
    assert all(0<=b['begin']-a['end']<.05 for a,b in pairwise(ears))
    assert [len(list(g)) for _,g in groupby(ears,lambda r:r['bt']>0)]==[115,61,146]
    assert [(i,r['bt']-r['bt_out']) for i,r in enumerate(ears) if r['bt']!=r['bt_out']]==[(115,1),(175,3)]
    assert all(r['bt']==20 for r in ears[116:175])
    a,b=ears[115],ears[175]
    during=[v for t,v in source.items() if a['t']<=t<=b['t']]
    assert len(during)==13 and all(0<y[0]-x[0]<6 and y[4]>x[4] and x[2]==y[2]==31
                                   for x,y in pairwise(during))
    ms,=[int(x.split()[1])for x in lines if x.startswith(b'next-screen-ms ')][-1:]
    assert ms==399
    s,e=during[0],during[-1]
    dt=e[0]-s[0]
    gap,=intervals(lines)
    assert b['t']<gap['previous'] and gap['seconds']==223.4 and gap['touch']==[31,31]
    idx=lines.index(b'display90 638.4 7 46')
    assert lines[idx+1]==b'present94 1139 575 217351.8 1387.47 0'
    assert lines[idx+2]==b'stalls94 2 0.02 217351.75 0.04 565 0'
    assert next(i for i,r in enumerate(cpu) if r['window']['ui']==6)==188
    x,y=cpu[188],cpu[-1]
    assert all(r['display'][0]==415 and r['window']['ui']==6 and not r['window']['minimized']
               for r in cpu[188:])
    assert y['levels']['ui']>x['levels']['ui'] and y['lcd']>x['lcd']
    assert x['wall']>b['end']
    load=calculate(cpu,source)
    load['ui_fps_completed_intervals_only']=load.pop('ui_fps')
    load['delayed_completed_only']=load.pop('delayed')
    load['unfinished_at_end']=True
    hold=read(WORK,'wake95a')[0]
    assert [r['wake'] for r in hold]==[False,True,True,False]
    assert all(not r['signal_errors'] and r['producer_updates'] and
               r['stale_waits']==int(not r['wake']) for r in hold)
    prints=read(WORK,'print95b')
    assert [(r['wake'],r['capture']) for r in prints]==[(a,b) for a in (False,True) for b in (False,True)]
    assert all(r['counters'][:2]==[100,100] and not r['counters'][-1] for r in prints)
    return dict(profile='PC52 retry94',real_phone=True,acoustic_verified=False,guidance_seen=False,
                concurrent_phone_bins=56,bt=sum(r['bt'] for r in ears),bt_windows=sum(r['bt_out'] for r in ears),
                middle_matches=59*20,next_screen_after_touch_ms=ms,
                window_from_trigger_s=[round(t-tap['start']/1000,3)for t in (a['begin'],a['end'])],
                playback_guest_span=round(dt,3),playback_guest_rate=round((e[1]-s[1])/32768/dt,5),
                playback_lcd=int(e[4]-s[4]),playback_video=b['video']-a['video'],
                observed_later_gap=gap,tk_event_section_ms=217351.75,arrivals_in_stall=565,draws_in_stall=0,
                constant_ui_cpu_span_s=round(y['wall']-x['wall'],3),lcd_during_cpu_plateau=y['lcd']-x['lcd'],
                cpu=load,synthetic_getmessage=hold,synthetic_tk=prints,real_stall_cause_proven=False)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
