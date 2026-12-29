"""Validate a real AA resume and track boundary against independent Windows and Android counts."""
from collections import Counter
from itertools import groupby,pairwise
import json
from check94_session import WORK,ROOT,verify,verify_counts,evidence,ledger,intervals


def report():
    if not __debug__:
        raise ValueError('checks required')
    def rows(folder,name):
        assert not (folder/(name+'.err')).stat().st_size
        return [json.loads(s) for s in (folder/(name+'.out')).read_bytes().splitlines()]
    a=rows(WORK,'outputs10')
    b=rows(ROOT,'meter15-2')
    tap=json.loads((WORK/'tap15-41.out').read_bytes())
    assert tap.keys()=={'start','answer'} and 0<tap['answer']-tap['start']<1000
    assert len(a)==184 and len(b)==142
    assert all(0<=y['begin']-x['end']<.01 for x,y in pairwise(a))
    assert all(0<y['wall']-x['wall']<2 for x,y in pairwise(b))
    assert [(k,len(list(g)))for k,g in groupby(b,lambda x:x['e'])]==[
        ('inactive',19),('concurrent',43),('inactive',80)]
    assert all(x['android']['music_route']==['a2dp'] and not x['android']['players']['guidance']
               and x['e']==evidence(x) and x['released']==x['closed']==0 and x['boundary']==x['auth']==1
               for x in b)
    source=ledger(15)
    for r in a:
        verify_counts(r)
        verify(r)
        s=source[r['t']]
        assert (s[2],s[4])==(r['touch'],r['lcd']) and s[9:]==[1,1,1,0,0,0,0,2,0]
        assert not r['ce'] and r['device']==r['bt_out']
    assert [(k,len(list(g))) for k,g in groupby(a,lambda x:bool(x['bt']))]==[
        (False,36),(True,48),(False,100)]
    assert all(r['bt']==r['bt_out']==20 for r in a[37:83])
    missing=[(i,r['bt']-r['bt_out']) for i,r in enumerate(a) if r['bt']!=r['bt_out']]
    assert missing==[(36,1),(83,4)]
    assert a[35]['touch']==41 and a[36]['touch']==a[-1]['touch']==44
    assert a[0]['begin']<tap['start']/1000<tap['answer']/1000<a[36]['begin']
    assert a[36]['begin']<=b[19]['wall']<=a[37]['end']
    start,end=source[a[0]['t']],source[a[-1]['t']]
    live=(ROOT/'live15.out').read_bytes().splitlines()
    assert not [r for r in intervals(live) if start[0]+14<=r['end']<=end[0]+10]
    return dict(real_phone=True,receiver='PC52 pressure94',route='A2DP',guide=False,acoustic_measurement=False,
                bt=sum(r['bt'] for r in a),bt_out=sum(r['bt_out'] for r in a),missing=missing,
                continuous_middle_reads=46*20,following_silent=100*20,phone=Counter(r['e'] for r in b),
                first_active_bin_after_action_start_s=[round(a[36][key]-tap['start']/1000,3)
                                                      for key in ('begin','end')],
                observation_s=round(end[0]-start[0],3),guest_rate=round((end[1]-start[1])/32768/(end[0]-start[0]),5),
                lcd_delta=end[4]-start[4],touch_delta=end[2]-start[2],aa_released=0,individual_sound_attribution=False)


def during_map():
    """Bound the second observation to the first 240 complete Windows windows."""
    if not __debug__:
        raise ValueError('checks required')
    def action(name):
        return json.loads((WORK/(name+'.out')).read_bytes())
    a=[json.loads(x) for x in (WORK/'outputs11.out').read_bytes().splitlines()[:240]]
    b=[json.loads(x) for x in (ROOT/'meter15-3.out').read_bytes().splitlines()]
    assert not (ROOT/'meter15-3.err').stat().st_size and len(a)==240 and len(b)==192
    assert all(0<=y['begin']-x['end']<.01 for x,y in pairwise(a))
    assert all(0<y['wall']-x['wall']<2 for x,y in pairwise(b))
    assert all(r['android']['music_route']==['a2dp'] and not r['android']['players']['guidance']
               and r['boundary']==r['auth']==1 and r['released']==r['closed']==0
               and r['e']==evidence(r) for r in b)
    assert [(k,len(list(g)))for k,g in groupby(b,lambda r:r['e'])]==[
        ('inactive',10),('quiet',1),('concurrent',82),('inactive',99)]
    assert [(k,len(list(g)))for k,g in groupby(a,lambda r:bool(r['bt']))]==[
        (False,109),(True,92),(False,39)]
    source=ledger(15)
    for r in a:
        verify_counts(r)
        verify(r)
        s=source[r['t']]
        assert (s[2],s[4])==(r['touch'],r['lcd']) and s[9:]==[1,1,1,0,0,0,0,2,0]
        assert not r['ce'] and r['device']==r['bt_out']
    assert all(r['bt']==r['bt_out']==20 for r in a[110:200])
    assert (a[109]['bt'],a[109]['bt_out'],a[200]['bt'],a[200]['bt_out'])==(16,16,10,9)
    t,d,p=(action(x) for x in ('trigger20','drag15-44','tap15-53'))
    assert t['start']<t['answer']<a[109]['begin']*1000<d['start']<d['answer']<d['end']<p['start']<p['answer']<a[200]['end']*1000
    assert d['total']==11200 and d['changed']==1689 and d['significant']==938
    assert [r for r in b if d['start']<=r['wall']*1000<=d['end']]
    assert all(r['e']=='concurrent' for r in b if d['start']<=r['wall']*1000<=d['end'])
    assert [a[i]['touch'] for i in (109,199,200)]==[44,53,57]
    start,end=source[a[109]['t']],source[a[200]['t']]
    live=(ROOT/'live15.out').read_bytes().splitlines()
    gap,=[s for s in intervals(live) if start[0]+14<=s['end']<=end[0]+10]
    assert (gap['seconds'],gap['lcd_delta'],gap['ui_count'])==(26.2,109,24)
    return dict(started_new_playback=True,phone=Counter(x['e'] for x in b),
                bt=sum(x['bt'] for x in a),bt_out=sum(x['bt_out'] for x in a),
                sample_map={k:d[k] for k in ('total','changed','significant')},
                display_gap=gap,guide=False,controls='AA music and TMAP, no separate CE lab',
                guest_rate=round((end[1]-start[1])/32768/(end[0]-start[0]),5),
                lcd_delta=int(end[4]-start[4]),observation_s=round(end[0]-start[0],3),
                verified_end_to_end=False)


if __name__=='__main__':
    print(json.dumps(dict(resume=report(),map=during_map()),indent=2,allow_nan=False))
