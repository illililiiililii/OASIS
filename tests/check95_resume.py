"""First manual AA playback on the reconnected live17. No phone data beyond counters."""
from itertools import groupby,pairwise
import json
from check95_hour import WORK,ROOT,read,ledger,evidence,verify_counts,totals,usage
from oasis92_levels import signals,route_label


def report():
    if not __debug__:
        raise ValueError('checks required')
    phone=read(ROOT,'meter17-1')
    audio=read(WORK,'outputs18')
    windows=read(WORK,'windowStudy9')
    tap=json.loads((WORK/'tap17-27.out').read_bytes())
    start=tap['start']/1000
    assert 0<tap['answer']/1000-start<1
    guest=ledger(17)
    assert len(phone)>180 and len(audio)>220 and len(windows)>180
    for series in (phone,audio):
        for item in series:
            sample=guest[item['t']]
            assert sample[2]==item['touch'] and sample[4]==item['lcd']
            assert sample[9:]==[1,1,1,0,0,0,0,2,0]
    for i in phone:
        assert evidence(i)==i['e'] and not i['android']['players']['guidance']
        if i['e']=='concurrent':
            assert i['android']['players']['media']==i['android']['focus']['media_focus']==1
            assert i['android']['music_route'][0]=='a2dp'
    phases=[(k,len(list(g))) for k,g in groupby(phone,key=lambda i:i['e'])]
    assert phases[:4]==[('inactive',11),('quiet',4),('concurrent',76),('quiet',1)]
    assert len(phases)==5 and phases[4][0]=='inactive'
    for i in audio:
        verify_counts(i)
        states=i['states']
        assert len(states)==20 and not i['ce']
        route_label(states)
        values=signals([tuple(int(bool(s&mask)) for mask in (1,2,4)) for s in states])
        assert all(i[k]==n for k,n in values.items())
    assert [k for k,_ in groupby(audio,key=lambda i:i['touch'])]==[27,29,40]
    assert [k for k,_ in groupby(audio,key=lambda i:bool(i['bt']))]==[False,True,False]
    heard=[i for i in audio if i['bt']]
    assert len(heard)==86 and all(i['bt']==i['bt_out']==20 for i in heard[1:-1])
    assert [(i['bt'],i['bt_out']) for i in (heard[0],heard[-1])]==[(2,1),(18,12)]
    raw=(ROOT/'live17.out').read_bytes().splitlines()
    end=next(k for k,r in enumerate(raw) if r.startswith(b'live90 3041.7 '))
    raw=raw[:end+1]
    assert [s for s in raw if s.startswith(b'sink92 ')]==[b'sink92 checking',b'sink92 recovered']
    assert [s for s in raw if s.startswith(b'A2DP91 ')]==[b'A2DP91 closed',b'A2DP91 open']
    assert [int(s.split()[1]) for s in raw if s.startswith(b'next-screen-ms ')]==[82,37,32,208]
    granted=[s for s in raw if s.startswith(b'AA90 focus-granted ')]
    assert len(granted)==4 and b'AA90 focus-release 58579831 2987.538' in raw
    assert all(not s.startswith((b'AA90 release ',b'AA90 cleanup ')) for s in raw)
    inside=[r for r in windows if heard[0]['end']<=r['wall']<=heard[-1]['begin']]
    points=[x for x in guest.values() if heard[0]['t']<=x[0]<=heard[-1]['t']]
    assert all(0<y[0]-x[0]<6 and y[4]>x[4] for x,y in pairwise(points))
    return dict(profile='bt-navi95',phone_phases=phases,output_rows=len(audio),samples=totals(audio),
                manual_play=True,recovered=True,focus_granted=len(granted),auth=1,release=0,
                first_output_window_s=[round(heard[0][k]-start,3) for k in ('begin','end')],
                unmatched_start_end=[1,6],clean_middle_samples=1680,paired_rows=len(inside),
                touch=[27,29,40],next_lcd_ms=[32,208],during_playback=usage(inside,guest),
                full_window=usage(windows,guest))


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
