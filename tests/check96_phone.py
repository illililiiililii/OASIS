"""Reconcile a manual Bluetooth -> pause -> resume trial in one PC52 session."""
from itertools import groupby,pairwise
import json

from check95_gui import study
from check95_hour import WORK,ROOT,read,ledger,evidence,verify_counts,usage,totals


def report():
    if not __debug__:
        raise ValueError('checks required')
    log=(ROOT/'live18.out').read_bytes().splitlines()
    stop=next(i for i,line in enumerate(log) if line.startswith(b'live90 1546.52 '))
    log=log[:stop+1]
    assert log[1]==b'prompt94 ring'
    assert [s for s in log if s.startswith(b'sink92 ')]==[b'sink92 checking',b'sink92 recovered']
    assert [s for s in log if s.startswith(b'A2DP91 ')]==[b'A2DP91 closed',b'A2DP91 open']
    events=[s.split() for s in log if s.startswith(b'AA90 ')]
    assert not any(e[1] in (b'cleanup',b'release',b'guide-6') for e in events)
    def event(name):
        t,=[float(e[-1]) for e in events if e[1]==name]
        return t
    assert event(b'attach')<event(b'auth')<event(b'frame')
    times=[int(line.split()[1]) for line in log if line.startswith(b'next-screen-ms ')]
    assert times==[92,51,601,200,140]
    phone=read(ROOT,'meter18-1')
    assert all(x['boundary']==2 and x['auth']==1 and not x['released'] and not x['closed']
               and evidence(x)==x['e'] and x['android']['music_route']==['a2dp'] for x in phone)
    phases=[(k,len(list(g))) for k,g in groupby(phone,lambda r:r['e'])]
    assert phases==[('inactive',11),('quiet',6),('concurrent',57),('inactive',21),('concurrent',106)]
    def clock(stem):
        r=json.loads((WORK/(stem+'.out')).read_bytes())
        assert 0<r['answer']-r['start']<3000
        return r['start']/1000
    start,pause,resume=map(clock,('trigger26','tap18-41','tap18-44'))
    assert phone[9]['wall']<start<phone[10]['wall']<phone[11]['wall']<phone[17]['wall']
    assert phone[72]['wall']<pause<phone[73]['wall']<phone[74]['wall']
    assert phone[92]['wall']<resume<phone[93]['wall']<phone[94]['wall']<phone[95]['wall']
    # Device protection ended the first monitor during repair. Do not use
    # those incomplete observations as clean audio or bridge the missing time.
    assert b'oasis92_levels.Protected' in (WORK/'outputs21.err').read_bytes()
    data=read(WORK,'outputs22')
    for x in data:
        verify_counts(x)
    assert all(x['begin']<x['end']<=y['begin'] for x,y in pairwise(data))
    assert [k for k,g in groupby(data,lambda r:r['touch'])]==[30,41,44,47]
    first,paused,second,tail=[list(g) for k,g in groupby(data,lambda r:bool(r['bt']))]
    assert list(map(len,(first,paused,second,tail)))==[48,23,124,13]
    assert totals(paused)['device']==0 and not totals(data)['ce']
    windows=read(WORK,'windowStudy13')
    guest=ledger(18)
    def phase(group):
        rows=[r for r in windows if group[0]['begin']<=r['wall']<=group[-1]['end']]
        return dict(usage=usage(rows,guest),output=totals(group))
    return dict(edition='bt-ring95',manual=True,auth_s=round(event(b'auth')-event(b'attach'),3),
                frame_s=round(event(b'frame')-event(b'attach'),3),release=0,phone=phases,
                sample_delay_s=[round(phone[i]['wall']-t,3) for i,t in [(17,start),(74,pause),(95,resume)]],
                input_to_next_lcd_ms=times[-3:],pre_repair_meter='excluded (protected)',
                first=phase(first),paused=totals(paused),resumed=phase(second),tail=totals(tail),
                resources=study(13,18),output=totals(data))


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
