"""Separate active LCD intervals before and after NAVI. Never assign a whole-session pass."""
from hashlib import sha256
import json
import sys
from check_a011_controls import R4,R6,R8,R11,R12,R13,R15,DRAINED,MIX,WAVE,TRIALS,receipts,summary
from check194_route import ROOT,TAGS,frames


def inspect(version,ref,*,tuner=False):
    prefix=TAGS[64]
    if tuner:
        from check_a011_tuner import TAG,audit
        if version not in (R11,R12,R13,R15,DRAINED,MIX):raise ValueError('only paired R11-R13 or R15 tuner')
        evidence=audit(version)
        assert evidence['same_session'] and evidence['exact_565']==42
        prefix=TAG
    number=TRIALS[version][2 if tuner else 1]
    path=ROOT/(prefix+number)
    assert path.resolve(strict=True)==path
    raw=(path/'closed89.json').read_bytes()
    r=json.loads(raw)
    clock=json.loads((path/'clock89.json').read_bytes())
    assert r['renderer']==summary(receipts(version))
    if version==WAVE:
        assert r['mix_wave_only'] is True and r['wave_submissions']
        assert 'full_mix_indices' not in r and 'full_mix_intervals' not in r
    if tuner:assert evidence['events']==r['navi']['events']
    return timeline(version,number,ref,r,clock,sha256(raw).hexdigest(),tuner=tuner)


def timeline(version,number,ref,r,clock,pin,*,tuner=False,isolated_clock=False,attach=False):
    allowed=(R11,R12,R13,R15,DRAINED,MIX) if tuner else (R4,R6,R8,R11,R12,R13,R15,DRAINED,MIX,WAVE)
    if isolated_clock:
        from check_a011_controls import rejected_clock
        if version!=R13 or tuner:raise ValueError('isolated R13 menu only')
    if attach:
        from check_a011_controls import ATTACH_R13
        if version!=R13 or tuner or isolated_clock or r['renderer'].get('ram_trial')!='attach-2229':
            raise ValueError('separate 2229 receiver trial required')
    if not __debug__ or version not in allowed or (ATTACH_R13 if attach else rejected_clock(ROOT) if isolated_clock else TRIALS[version][2 if tuner else 1])!=number:
        raise ValueError('matched recording required')
    assert r['tls'] and r['media'] and clock['tick_hz']==32768 and not clock['terminal_time_error']
    if version in (R11,R12,R13,R15,DRAINED,MIX,WAVE):
        if r['video']!=42 or not r['navi']['same_session'] or not r['goodbye'] or not r['exit_seen']:
            raise ValueError(f'incomplete {version.split("-")[-1]} session or return')
    assert r['audio_sent']==66 and r['guide']==12 and r['capture']['source']=='dma'
    before,=[q for q in r['navi']['events'] if q['name']=='before']
    assert before['video']==30 and before['parks']==before['returns']==0
    def stamps(side,ch,code):
        return [e[0] for e in r['ledger'] if e[1:4]==[side,ch,code]]
    sent=stamps('tx',3,0)
    captured=stamps('rx',3,0x8004)
    assert len(sent)==len(captured)==r['video'] and r['video'] in (30,42)
    tx=sent[:30]
    rx=captured[:30]
    assert rx[-1]<=before['tick']
    music=stamps('tx',4,0)
    guide=stamps('tx',6,0)
    accepted=stamps('rx',6,0x8004)
    assert len(rx)==len(tx)==30 and len(music)==66 and len(guide)==len(accepted)==12
    assert max(music[-1],accepted[-1])<=before['tick']
    assert all(a<=b for a,b in zip(guide,accepted,strict=True))
    assert all(seq==sorted(seq) for seq in (tx,rx,music,guide,accepted))
    assert len({s['sha256'] for s in r['surfaces']})==r['video']
    assert len(r['ack'])==len(r['surfaces'])==r['video'] and r['video']>=30
    age=[]
    for i,(start,end) in enumerate(zip(sent,captured,strict=True)):
        ack,s=r['ack'][i],r['surfaces'][i]
        assert s['tick']==end and s['ok'] and s['n']==i+1 and s['x']==i*11
        assert start<=end and (not i or start>=captured[i-1])
        assert (ack['h264_sha256'],s['sha256'])==ref[i]
        assert ack['guest_ticks']==end-start
        age.append(end-start)
    gaps=[b-a for a,b in zip(rx,rx[1:])]
    assert min(gaps)>0
    def ms(t):return round(t*1000/clock['tick_hz'],3)
    def p95(values):return ms(sorted(values)[(len(values)*95-1)//100])
    def span(start,end):
        return [i+1 for i in range(1,len(rx)) if rx[i]>start and rx[i-1]<end]
    overlap=span(guide[0],accepted[-1])
    assert overlap and music[0]<=accepted[-1] and music[-1]>=guide[0]
    # The screen belongs to the native UI while parked. Never include
    # this interval in the AA frame gaps or hide an incomplete comeback.
    resume=None
    if len(sent)>30:
        grant,=[q for q in r['navi']['events'] if q['name']=='granted']
        back,=[q for q in r['navi']['events'] if q['name']=='back']
        assert grant['video']==30 and back['video']==42 and r['ack'][30]['keyframe']
        assert all(e['parks']==e['returns']==1 for e in (grant,back))
        assert before['tick']<grant['tick']<=sent[30] and captured[-1]<=back['tick']
        after=[b-a for a,b in zip(captured[30:],captured[31:])]
        assert min(after)>0
        resume=dict(verified_frames=12,grant_to_first_ms=ms(captured[30]-grant['tick']),
                    p95_age_ms=p95(age[30:]),max_gap_ms=ms(max(after)),last_gap_ms=ms(after[-1]))
    if tuner:
        events=r['navi']['events']
        names=['map','map-home','home-fm','opened','fm','dmb','fm-one','fm-nav','fm-map-home','home-aa']
        parked=events[events.index(before)+1:events.index(grant)]
        assert [e['name'] for e in parked]==names and events.index(back)>events.index(grant)
        route=[before,*parked,grant]
        assert all(a['tick']<b['tick'] for a,b in zip(route,route[1:]))
        assert all(e['parks']==1 and e['returns']==0 and e['video']==30 for e in parked)
        resume.update(parked_ms=ms(grant['tick']-before['tick']),
                      home_aa_to_first_ms=ms(captured[30]-parked[-1]['tick']))
    return dict(version=version,trial=number,receipt=pin,resume=resume,
                verified_frames=30,simulated=True,whole_session_pass=None,
                first_age_ms=ms(age[0]),p95_age_ms=p95(age[:30]),p95_gap_ms=p95(gaps),
                max_gap_ms=ms(max(gaps)),max_ends_at=gaps.index(max(gaps))+2,
                last_gap_ms=ms(gaps[-1]),guide_interval_ends=overlap,
                music_send_interval_ends=span(music[0],music[-1]),
                observed_fps=round(29*32768/(rx[-1]-rx[0]),3))


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--r6'],['--r11'],['--r11-tuner'],['--r12'],['--r12-tuner'],['--r13'],['--r13-tuner'],['--media-head'],['--media-head-tuner'],['--full-mix'],['--full-mix-tuner'],['--mix-wave']):
        raise ValueError('only fixed menu recordings')
    ref=list(frames())
    assert len(ref)==42
    versions={(): (R4,),('--r6',):(R4,R6),('--r11',):(R8,R11)}
    versions.update({('--r11-tuner',):(R11,),('--r12',):(R12,),('--r12-tuner',):(R12,)})
    versions.update({('--media-head',):(R12,DRAINED),('--media-head-tuner',):(R12,DRAINED)})
    versions.update({('--full-mix',):(R12,MIX),('--full-mix-tuner',):(R12,MIX)})
    versions.update({('--r13',):(R12,R13),('--r13-tuner',):(R12,R13)})
    versions[('--mix-wave',)]=(R12,WAVE)
    tuner=any(a.endswith('-tuner') for a in sys.argv[1:])
    print(json.dumps([inspect(v,ref,tuner=tuner) for v in versions[tuple(sys.argv[1:])]],indent=2))
