"""Correlate the first video stall with real WaveOut calls, separately from music restart."""
import json
import sys

from check_a011_overlap import R12,DRAINED,MIX,trial,reference,frames,ROOT,TAG,TAGS,ROW,sha256,TRIALS


def window(folder,row):
    raw=(folder/'closed89.json').read_bytes()
    assert sha256(raw).hexdigest()==row['closed']
    r=json.loads(raw)
    a,b=[x['tick'] for x in r['surfaces'][:2]]
    data=(folder/'stages64.bin').read_bytes()
    assert sha256(data).hexdigest()==r['stage_sha']
    seq=[(t,k,ch,c) for _,t,k,ch,c,_,_,_ in ROW.iter_unpack(data) if a<=t<=b]
    i=max(range(len(seq)-1),key=lambda j:seq[j+1][0]-seq[j][0])
    left,right=seq[i][0],seq[i+1][0]
    assert seq[i][1:]==(1,6,0) and seq[i+1][1:]==(2,4,32772)
    assert sum(x[1:]==(1,6,0) for x in seq[:i+1])==4
    assert round((right-left)*1000/32768,3)==row['split']['guide4_to_music_ack_marker_ms']
    writes=r['wave_submissions']
    assert all(x['begin']<=x['end'] for x in writes)
    assert all(x['end']<=y['begin'] for x,y in zip(writes,writes[1:]))
    overlap=[x for x in writes if x['end']>=left and x['begin']<=right]
    assert overlap and left<=overlap[0]['begin']<=overlap[-1]['end']<=right
    dma=[t for t,planned,*rest in r['bus']['events'] if planned is not None and left<=t<=right]
    assert dma==sorted(set(dma))
    intervals={}
    if r['renderer'].get('ram_trial')==MIX:
        from check_a011_wave_boundary import mix_intervals
        active=[]
        for begin,end in mix_intervals(r):
            if end>left and begin<right:
                assert left<=begin<=end<=overlap[0]['begin']
                active.append([begin-left,end-left])
        intervals=dict(mix_before_write=active,total_mix_ticks=sum(y-x for x,y in active))
    return dict(**intervals,gap=right-left,until_first_write=overlap[0]['begin']-left,
                inside_writes=sum(x['end']-x['begin'] for x in overlap),
                submissions=len(overlap),failures=sum(bool(x['result']) for x in overlap),
                dma_events=len(dma),to_credit=right-overlap[-1]['end'])


def report(tuner,variant=DRAINED):
    if variant not in (DRAINED,MIX):raise ValueError('fixed RAM variants only')
    if not __debug__ or type(tuner) is not bool:raise ValueError('fixed synthetic CE traces only')
    tag=TAG if tuner else TAGS[64]
    pair=[TRIALS[v][1+int(tuner)] for v in (R12,variant)]
    motion=reference('r12-'+pair[1]+'-motion')
    onset=reference('r12-'+pair[1]+'-signal')['cases']
    ref=list(frames())
    assert len(ref)==42
    results=[]
    for v,n,m,s in zip((R12,variant),pair,motion,onset,strict=True):
        row=trial(n,ref,v)
        if v==R12:assert row==reference('r12-'+n+'-overlap')['cases'][0]
        assert row['closed']==m['receipt']==s['receipt'] and row['trial']==m['trial']==s['trial']==n
        assert row['max_gap_ms']==m['max_gap_ms'] and m['max_ends_at']==row['max_gap_ends']==2
        assert row['signal']['coincident'] and row['simultaneous_ends']
        results.append(dict(observed=row,guide4_ticks=window(ROOT/(tag+n),row)))
    return dict(physical=False,synthetic=True,release=False,ticks_per_second=32768,cases=results)


if __name__=='__main__':
    if sys.argv[1:] not in (['--menu'],['--tuner'],['--mix-menu'],['--mix-tuner']):raise ValueError('choose one pair')
    print(json.dumps(report(sys.argv[1].endswith('-tuner'),MIX if sys.argv[1].startswith('--mix-') else DRAINED),indent=2,allow_nan=False))
