"""Reconcile 09:00 PC52 navigation request, loss of phone media focus and manual return."""
from itertools import groupby,pairwise
import json

from check95_hour import ROOT,WORK,read,ledger,evidence,verify_counts,calculate,usage,totals,NAMES


def groups(rows,fn):
    return [(key,len(list(g))) for key,g in groupby(rows,key=fn)]


def report():
    if not __debug__:
        raise ValueError('assertions required')
    log=(ROOT/'live17.out').read_bytes().splitlines()
    end=next(k for k,s in enumerate(log) if s.startswith(b'live90 3769.67 '))
    log=log[:end+1]
    assert log[1]==b'prompt94 navi'
    assert [l for l in log if l.startswith(b'A2DP91 ')]==[b'A2DP91 closed',b'A2DP91 open']
    events=[l.split()[1] for l in log if l.startswith(b'AA90 ')]
    assert not any(e.startswith((b'guide-',b'end-',b'room-',b'release',b'cleanup')) for e in events)
    assert events.count(b'request-navigation')==1
    assert events[-13:]==[b'request-media',b'focus-granted']*2+[
        b'request-navigation',b'focus-granted']+[b'request-media',b'focus-granted']*3+[b'focus-release']
    assert log.index(b'AA90 request-navigation 63925123 3529.921')<log.index(b'AA90 focus-granted 63925123 3529.922')
    assert [int(l.split()[1]) for l in log if l.startswith(b'next-screen-ms ')][-2:]==[170,158]
    guest=ledger(17)
    phone=read(ROOT,'meter17-2')
    audio=read(WORK,'outputs19')
    windows=read(WORK,'windowStudy10')
    header,*fine=read(WORK,'periods5')
    assert (len(phone),len(audio),len(windows),len(fine))==(206,397,366,1122)
    assert all(r['boundary']==2 and r['auth']==1 and not r['released'] and not r['closed']
               and r['android']['music_route']==['a2dp'] and evidence(r)==r['e'] for r in phone)
    phases=groups(phone,lambda r:r['e'])
    assert phases==[('inactive',24),('quiet',1),('concurrent',94),('inactive',46),('quiet',1),('concurrent',40)]
    assert groups(phone,lambda r:r['android']['focus']['media_focus'])==[(0,24),(1,95),(0,46),(1,41)]
    assert [i for i,r in enumerate(phone) if r['android']['players']['guidance']]==[119]
    transition=phone[119]['android']
    assert transition['players']==dict(started=2,media=1,guidance=1) and not transition['focus']['media_focus']
    assert not any(r['android']['players']['started'] for r in phone[120:165])
    for r in audio:
        verify_counts(r)
        assert len(r['states'])==20 and all(type(k) is int and k in range(8) for k in r['states'])
        assert [sum(x&mask==mask for x in r['states']) for mask in (1,2,4,5,6,7)]==[r[k] for k in NAMES]
        assert (r['touch'],r['lcd'])==(guest[r['t']][2],guest[r['t']][4])
    assert all(0<=b['begin']-a['end']<.2 for a,b in pairwise(audio))
    chunks=[(k,list(g)) for k,g in groupby(audio,lambda r:bool(r['bt'])+2*bool(r['ce']))]
    assert [(k,len(g)) for k,g in chunks]==[(0,61),(1,106),(0,2),(2,5),(0,46),(1,87),(0,90)]
    initial,guide,resumed=[chunks[n][1] for n in (1,3,5)]
    tap=json.loads((WORK/'tap17-49.out').read_bytes())
    trigger=json.loads((WORK/'trigger24.out').read_bytes())
    assert trigger['start']<trigger['answer']<initial[0]['begin']*1000
    assert guide[-1]['end']<tap['start']/1000<tap['answer']/1000<resumed[0]['begin']
    assert [k for k,g in groupby(audio,lambda r:r['touch'])]==[40,49,52]
    assert guest[3528.73][14:]==[0,0,2,0] and guest[3533.74][14:]==[149760,0,56,0]
    assert all(r[14:]==[266240,0,98,0] for t,r in guest.items() if 3538.74<=t<=3769.67)
    def phase(rows):
        batch=[r for r in windows if rows[0]['begin']<=r['wall']<=rows[-1]['end']]
        return dict(usage=usage(batch,guest),output=totals(rows))
    return dict(edition='bt-navi95',manual=True,automatic_return_observed=False,
                authentication=1,release=0,request='navigation',phone_phases=phases,
                transition=transition,first=phase(initial),guidance=totals(guide),final=phase(resumed),
                seconds_before_tap=round(tap['start']/1000-guide[-1]['end'],3),
                first_output_s=[round(resumed[0][k]-tap['start']/1000,3) for k in ('begin','end')],
                dma_bytes=266240,host_blocks=96,next_lcd_ms=[170,158],output=totals(audio),
                device_period=calculate(header,fine,guest),all_windows=usage(windows,guest))


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
