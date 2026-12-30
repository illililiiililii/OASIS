"""Read-only reconciliation of the second live18 manual trial. No phone access."""
from itertools import groupby,pairwise
import json

from check95_continuity import capture,measured
from check95_gui import study
from check95_hour import ROOT,WORK,evidence,ledger,read,totals,usage,verify_counts


def report():
    if not __debug__:
        raise ValueError('checks required')
    lines=(ROOT/'live18.out').read_bytes().splitlines()
    end=next(i for i,r in enumerate(lines) if r.startswith(b'live90 3027.69 '))
    lines=lines[:end+1]
    assert lines[1]==b'prompt94 ring'
    assert lines.count(b'phone92 claimed')==lines.count(b'A2DP91 open')==1
    ev=[r.split()[1] for r in lines if r.startswith(b'AA90 ')]
    assert ev.count(b'auth')==ev.count(b'frame')==1
    assert not any(k.startswith((b'guide-',b'end-',b'cleanup',b'release')) for k in ev)
    assert ev[-4:]==[b'request-combined',b'focus-granted',b'ring-waited',b'focus-release']
    touches=[int(r.split()[1]) for r in lines if r.startswith(b'next-screen-ms ')]
    assert touches[-2:]==[193,257]
    phone=read(ROOT,'meter18-2')
    assert all(x['boundary']==2 and x['auth']==1 and not x['released'] and not x['closed']
               and evidence(x)==x['e'] and x['android']['music_route']==['a2dp'] for x in phone)
    phases=[(k,len(list(g))) for k,g in groupby(phone,lambda x:x['e'])]
    assert phases==[('inactive',37),('quiet',1),('concurrent',91),('inactive',41),
                    ('quiet',1),('concurrent',28)]
    assert [i for i,r in enumerate(phone) if r['android']['players']['guidance']]==[129]
    def stamp(stem):
        r=json.loads((WORK/(stem+'.out')).read_bytes())
        assert 0<=r['answer']-r['start']<3000
        return r['start']/1000
    trigger,tap=map(stamp,('trigger27','tap18-57'))
    guest=ledger(18)
    regular=read(WORK,'outputs23')
    assert len(regular)==396 and [k for k,g in groupby(regular,lambda x:x['touch'])]==[47,52,57,60]
    for r in regular:
        verify_counts(r)
        assert (r['touch'],r['lcd'])==(guest[r['t']][2],guest[r['t']][4])
    assert all(0<=b['begin']-a['end']<.05 for a,b in pairwise(regular))
    chunks=[list(g) for _,g in groupby(regular,lambda r:(bool(r['bt']),bool(r['ce'])))]
    assert list(map(len,chunks))==[62,106,2,6,41,86,93]
    _,first,_,voice,quiet,resumed,_=chunks
    assert totals(quiet)['device']==0
    assert all(r['bt_out'] and not r['ce'] for r in first+resumed)
    assert all(r['ce_out'] and not r['bt'] for r in voice)
    detail=capture(7,18)
    _,*fast=read(WORK,'periods7')
    seen=[(t/1e6,v) for t,v in measured(fast)]
    heard=[t for t,v in seen if v&2]
    before=[t for t,v in seen if v==5 and t<heard[0]]
    after=[t for t,v in seen if v==5 and t>heard[-1]]
    assert trigger<before[0]<before[-1]<heard[0]<heard[-1]<tap<after[0]
    assert phone[129]['wall']<heard[0] and quiet[0]['begin']<tap<quiet[-1]['end']
    assert not any(v for t,v in seen if heard[-1]<t<tap)
    # Only deltas around this request. Earlier stock sounds used two blocks.
    wave=[list(map(int,s.split()[2:])) for s in lines if s.startswith(b'wave95 ')]
    assert len(wave)==5
    delta=[v-u for u,v in zip(wave[1],wave[-1],strict=True)]
    assert delta==[257920,0,31,70181,31,19099,52,93,0,0,0]
    assert delta[3]+delta[5]==960*delta[7]
    windows=read(WORK,'windowStudy14')
    def phase(rows):
        obs=[r for r in windows if rows[0]['begin']<=r['wall']<=rows[-1]['end']]
        values=usage(obs,guest)
        fields=['guest_rate','wall_s','lcd_delta','video_delta','main','host_load_pct']
        return dict(**{k:values[k]for k in fields},output=totals(rows),
                    decoded_per_wall_s=round(values['video_delta']/values['wall_s'],3))
    return dict(profile='PC52 ring95',phone=phases,manual_resume=True,release_count=0,
                guidance_player_seen=True,touch_to_next_lcd_ms=touches[-2:],normal=totals(regular),
                moments_s=dict(play_to_first_pair=round(before[0]-trigger,3),
                               last_bt_to_ce=round(heard[0]-before[-1],3),
                               ce_end_to_manual=round(tap-heard[-1],3),
                               manual_to_first_pair=round(after[0]-tap,3)),
                fast=detail,pcm=dict(dma_bytes=delta[0],buffers=delta[2],active_frames=delta[3],
                partial_blocks=delta[4],padded=delta[5],nonzero_blocks=delta[6],host_blocks=delta[7],
                source_drops=delta[8],reset_discard=delta[9],output_errors=delta[10]),
                first=phase(first),resumed=phase(resumed),resources=study(14,18))


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
