"""Validate warm A2DP playback and pause from existing synchronized samples."""
from collections import Counter
from itertools import groupby,pairwise
import json

from check92_output_report import verify,verify_counts
from check92_pair import ledger,ROOT,WORK
from oasis75_route import evidence


def report():
    if not __debug__:
        raise ValueError('checks required')
    def read(folder,stem):
        assert not (folder/(stem+'.err')).stat().st_size
        return list(map(json.loads,(folder/(stem+'.out')).read_bytes().splitlines()))
    data,phone=read(WORK,'outputs8'),read(ROOT,'meter14-2')
    trigger=json.loads((WORK/'trigger18.out').read_bytes())
    assert trigger['answer']>=trigger['start']
    start=trigger['start']/1000
    assert (len(data),len(phone))==(165,126)
    assert all(0<=b['begin']-a['end']<.05 for a,b in pairwise(data))
    assert all(0<b['wall']-a['wall']<2 for a,b in pairwise(phone))
    source=ledger(14)
    for r in data:
        verify_counts(r)
        verify(r)
        row=source[r['t']]
        assert row[9:]==[1,1,1,0,0,0,0,2,0] and (row[2],row[4])==(r['touch'],r['lcd'])
        assert r['ce']==0 and r['device']==r['bt_out']
    unmatched=[(i,r['bt']-r['bt_out']) for i,r in enumerate(data) if r['bt']!=r['bt_out']]
    assert unmatched==[(157,1)]
    bins=[list(g) for _,g in groupby(data,lambda r:bool(r['bt_out']))]
    assert [len(g) for g in bins]==[139,19,7]
    before,play,pause=bins
    assert before[0]['begin']<start<before[-1]['end']
    assert all(r['bt_out']>=2 for r in play)
    assert all(r['android']['music_route']==['a2dp'] and not r['android']['players']['guidance']
               and r['boundary']==2 and r['auth']==1 and r['released']==r['closed']==0
               and r['e']==evidence(r) for r in phone)
    assert any(play[0]['end']<r['wall']<play[-1]['begin'] and r['e']=='concurrent' for r in phone)
    assert phone[-1]['wall']>pause[0]['end'] and phone[-1]['e']=='inactive'
    rows=[r for t,r in source.items() if before[-1]['t']<=t<=pause[0]['t']]
    a,b=rows[0],rows[-1]
    assert len(rows)==6 and a[2]==62 and b[2]==65
    assert all(0<q[0]-p[0]<6 and q[4]>p[4] and q[1]>p[1] for p,q in pairwise(rows))
    elapsed=round(b[0]-a[0],3)
    return dict(profile=52,driver='carry93',peer='phone',mode='external BT',warm=True,
                samples=len(data)*20,phone=Counter(r['e'] for r in phone),
                bt=sum(r['bt'] for r in data),bt_out=sum(r['bt_out'] for r in data),
                bt_only=unmatched,perfect_pairing=False,strict_failed_bins=[],
                output_start_s=[round(play[0][k]-start,3) for k in ('begin','end')],
                paused_silent_samples=len(pause)*20,ce_output_samples=0,guidance_observed=False,
                elapsed_s=elapsed,cpu_s=round(b[8]-a[8],3),ce_rate=round((b[1]-a[1])/32768/elapsed,5),
                lcd_delta=int(b[4]-a[4]),concurrent_lab='PC52 reverse control')


if __name__=='__main__':
    print(json.dumps(report(),allow_nan=False,indent=2))
