"""Relate verified 20-ms markers to actual .061 DMA events, not packet times."""
from array import array
from bisect import bisect_right
from hashlib import sha256
import json
import sys

from check89_closed import marked_windows,spectral
from check199_capture import capture,ROW
from check_a011_motion import R6,ROOT,TAGS,TRIALS,frames,inspect
from check_a011_tuner import TAG
from check_a011_controls import receipts,summary,R8,IDLE_R8,R11,R12,R13,DRAINED,MIX
from check_a011_handoff import reference


def dma_windows(events,periods,n):
    # The original 48 kHz sink resets its rate converter on each DMA stop.
    # Associate samples with the transfer that supplied them. No invented
    # per-sample timestamps or merging of time across a hardware reset.
    ends=[]
    stamps=[]
    position=total=period=0
    for row in events:
        if row[1] is None:
            assert position==periods[period] and position>0
            total+=position*160//147
            position=0
            period+=1
            continue
        assert row[5]==2080 and (not stamps or row[0]>stamps[-1])
        position+=row[5]
        ends.append(total+position*160//147)
        stamps.append(row[0])
    assert period+1==len(periods) and position==periods[period]
    assert ends[-1]==n
    return [(stamps[bisect_right(ends,k)],stamps[bisect_right(ends,k+959)])
            for k in range(0,n-959,960)]


def split_gap(folder,r,start,end):
    raw=(folder/'stages64.bin').read_bytes()
    assert sha256(raw).hexdigest()==r['stage_sha']
    rows=[(t,k,ch,code,size) for _,t,k,ch,code,size,_,_ in ROW.iter_unpack(raw)
          if start<=t<=end]
    send,=[t for t,way,ch,op,_ in r['ledger']
           if start<=t<=end and (way,ch,op)==('tx',3,0)]
    received,=[t for t,k,ch,code,_ in rows if (k,ch,code)==(1,3,0)]
    assert start<=send<=received<=end
    music=[n for t,k,ch,code,n in rows if (k,ch,code)==(11,4,4096)]
    guides=[t for t,k,ch,code,size in rows if (k,ch,code,size)==(1,6,0,650)]
    assert len(guides)==12 and music
    assert all(b[0]>=a[0] for a,b in zip(rows,rows[1:]))
    left,right=max(zip(rows,rows[1:]),key=lambda pair:pair[1][0]-pair[0][0])
    assert left[0]==guides[3] and right[1:4]==(2,4,32772)
    def ms(t):return round(t*1000/32768,3)
    return dict(peer_send_ms=ms(send-start),send_to_ce_ms=ms(received-send),
                ce_to_verified_scan_ms=ms(end-received),aac_blocks=len(music),
                aac_reported_ms=sum(music),guide4_to_music_ack_marker_ms=ms(right[0]-left[0]),
                wave_buffers_in_interval=sum(left[0]<=t<right[0] and op==9
                                              for t,op,hz,n in r['wave']))


def pair(version):
    if version in (R11,R12,R13,DRAINED,MIX):return TRIALS[version][1:]
    if version==R8:return TRIALS[R8][1],IDLE_R8
    if version==R6:return TRIALS[R6][1:]
    raise ValueError('verified menu pair required')


def trial(number,ref,version=R6):
    assert number in pair(version)
    controls=number==TRIALS[version][1]
    control_key={R6:'r6-2134-compare',R8:'r8-2154-compare',R11:'r11-2184-compare',R12:'r12-2194-compare',R13:'r13-2224-compare',DRAINED:'r12-2204-compare',MIX:'r12-2214-compare'}[version]
    if version in (R11,DRAINED,MIX) or (controls and version==R13):
        menu=reference(control_key)
        assert not menu['exact_screen_pass'] and menu['identical_to_2154']==30
    tuner_key={R6:'r6-tuner',R8:'r8-tuner',R11:'r11-tuner',R12:'r12-tuner',R13:'r13-tuner',DRAINED:'r12-2205-tuner',MIX:'r12-2215-tuner'}[version]
    folder=ROOT/((TAGS[64] if controls else TAG)+number)
    assert folder.resolve(strict=True)==folder
    raw=(folder/'closed89.json').read_bytes()
    r=json.loads(raw)
    if controls:
        stored=reference(control_key)['motion']
        assert inspect(version,ref)==(stored[1] if version==R6 else stored)
    else:
        assert r['navi']['events']==reference(tuner_key)['events']
        if version in (R11,R12,R13,DRAINED,MIX):
            from check_a011_tuner import audit
            assert json.loads(json.dumps(audit(version)))==reference(tuner_key)
    assert r['renderer']==summary(receipts(version)) and r['navi']['same_session']
    assert r['tls'] and r['goodbye'] and r['exit_seen'] and r['audio_sent']==66 and r['guide']==12
    assert r['video']==len(ref)==42
    for a,s,(wire,screen) in zip(r['ack'],r['surfaces'],ref,strict=True):
        assert a['h264_sha256']==wire and s['ok'] and s['sha256']==screen
    clock=json.loads((folder/'clock89.json').read_bytes())
    assert clock['tick_hz']==32768 and not clock['terminal_time_error']
    count,(_,bus,actual)=capture(folder,r)
    levels=spectral(folder/'synthetic.wav')
    assert levels['pcm_sha256']==sha256(actual).hexdigest()
    if controls:assert levels==reference(control_key)['checks']['signal']
    n=len(actual)//4
    windows=dma_windows(r['bus']['events'],r['capture']['dma_periods'],n)
    music,prompt=marked_windows(array('h',actual),n)
    overlap=sorted(set(music)&set(prompt))
    assert len(overlap)==levels['coincident'] and overlap
    lcd=[s['tick'] for s in r['surfaces'][:30]]
    assert lcd==sorted(set(lcd))
    def intervals(indices):
        # Count each observed delivery interval only once.
        spans=set()
        for i in indices:
            a,b=windows[i]
            assert lcd[0]<a<=b<lcd[-1]
            spans.update(range(bisect_right(lcd,a)+1,bisect_right(lcd,b)+2))
        return sorted(spans)
    gaps=[b-a for a,b in zip(lcd,lcd[1:])]
    largest=gaps.index(max(gaps))+2
    assert largest==2
    breakdown=split_gap(folder,r,lcd[0],lcd[1])
    stop,=[e[0] for e in r['ledger'] if e[1:4]==['tx',6,0x8002]]
    return dict(trial=number,closed=sha256(raw).hexdigest(),dma_count=count,bytes=len(bus),
                split=breakdown,signal=levels,music_ends=intervals(music),guide_ends=intervals(prompt),
                simultaneous_ends=intervals(overlap),max_gap_ends=largest,
                max_gap_ms=round(max(gaps)*1000/32768,3),
                guide_after_stop=sum(windows[i][0]>stop for i in prompt),
                guide_straddles_stop=sum(windows[i][0]<=stop<windows[i][1] for i in prompt))


if __name__=='__main__':
    choices={():R6,('--r8',):R8,('--r11-menu',):R11,('--r11-tuner',):R11,('--r12-menu',):R12,('--r12-tuner',):R12}
    choices[('--r12-menu-stop',)]=choices[('--r12-tuner-dry',)]=R12
    choices[('--r13-menu',)]=choices[('--r13-tuner',)]=R13
    if not __debug__ or tuple(sys.argv[1:]) not in choices:raise ValueError('saved observations only')
    version=choices[tuple(sys.argv[1:])]
    ref=list(frames())
    tuner=sys.argv[1:] in (['--r11-tuner'],['--r12-tuner'],['--r12-tuner-dry'],['--r13-tuner'])
    numbers=(pair(version)[int(tuner)],) if version in (R11,R12,R13) else pair(version)
    result=dict(physical=False,synthetic=True,clock='guest DMA transfer ticks',
                cases=[trial(k,ref,version) for k in numbers])
    if version in (R11,R12,R13):
        from check_a011_rejoin_gap import measure
        row,=result['cases']
        folder=ROOT/((TAG if tuner else TAGS[64])+row['trial'])
        raw=(folder/'closed89.json').read_bytes()
        assert sha256(raw).hexdigest()==row['closed']
        if tuner:
            result['tuner_verified']=True
        else:
            menu=reference({R11:'r11-2184-compare',R12:'r12-2194-compare',R13:'r13-2224-compare'}[version])
            assert row['closed']==menu['motion']['receipt'] and menu['exact_screen_pass'] is False
            result['exact_screen_pass']=False
        if version==R13:
            from check_a011_head_signal import inspect as head
            result['rejoin']=head(version,tuner)
            assert result['rejoin']['receipt']==row['closed']
            assert result['rejoin']['trial']==row['trial']
        elif sys.argv[1].endswith(('-stop','-dry')):
            from check_a011_stopped import interrupted
            result['interruption']=interrupted(folder,json.loads(raw),dry=tuner)
        else:
            result['rejoin']=measure(folder,json.loads(raw))
    print(json.dumps(result,indent=2,allow_nan=False))
