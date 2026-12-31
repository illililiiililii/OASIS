"""Track the first restarted music block to the virtual DMA transfer that contains it."""
from hashlib import sha256
import json
import sys

from check_a011_controls import TRIALS,R12,R13,DRAINED,MIX,WAVE,summary,receipts
from check_a011_restart_receipt import around_restart,relay,blocks,clips,pin,ROW,reference,ROOT,TAGS,TAG
from check_a011_rejoin_gap import capture,verified_mixer_blocks,span


def transfer(events,lo,hi,start):
    # A stop splits the sample count. Never assign elapsed audio time
    # across a stopped device or interpolate individual sample timestamps.
    pos=0
    cuts=[]
    for event in events:
        tick,planned=event[:2]
        if planned is None:
            if lo<pos<=hi:cuts.append((pos,tick-start))
            continue
        size=event[5]
        assert size==2080 and tick>=planned
        if pos<=hi<pos+size:
            assert tick>=start and all(a[0]<b[0] and a[1]<=b[1] for a,b in zip(cuts,cuts[1:]))
            edges=[lo,*[c[0] for c in cuts],hi]
            return dict(transfer_tick=tick-start,offset_in_transfer=hi-pos,
                        stop_ticks=[c[1] for c in cuts],zero_frames_per_period=[b-a for a,b in zip(edges,edges[1:])])
        pos+=size
    raise ValueError('active sample outside DMA log')


def inspect(version,tuner):
    if not __debug__ or version not in (R12,R13,DRAINED,MIX,WAVE) or (version==WAVE and tuner):raise ValueError('R12 pair only')
    n=TRIALS[version][2 if tuner else 1]
    folder=ROOT/((TAG if tuner else TAGS[64])+n)
    assert folder.resolve(strict=True)==folder
    raw=(folder/'closed89.json').read_bytes()
    r=json.loads(raw)
    assert r['renderer']==summary(receipts(version))
    assert r['tls'] and r['goodbye'] and r['restart'] and r['exit_seen'] and r['navi']['same_session']
    assert r['audio_sent']==66 and r['guide']==12 and r['video']==len(r['ack'])==42
    baseline=reference('r12-restart-input')
    assert r['pilot']['37']==pin(clips(37))==baseline['input_sha256']
    _,(pcm,bus,_)=capture(folder,r)
    rows=list(verified_mixer_blocks(r,pcm,bus))
    assert len(rows)*2==len(r['saf']['edges']) and rows[-1][1]*4==len(pcm)
    tx=[(t,op) for t,d,ch,op,_ in r['ledger'] if d=='tx' and ch==4]
    tick,=[t for ((t,k),(u,l),(v,m)) in zip(tx,tx[1:],tx[2:])
           if t==u==v and (k,l,m)==(0x8002,0x8001,0)]
    trace=(folder/'stages64.bin').read_bytes()
    assert sha256(trace).hexdigest()==r['stage_sha']
    music=[(u-tick,k,c) for _,u,k,ch,c,_,_,_ in ROW.iter_unpack(trace) if u>=tick and ch==4][:9]
    assert [(k,c) for dt,k,c in music]==[(1,32770),(1,32769)]+[(1,0),(11,4096),(2,32772)]*2+[(1,0)]
    assert all(a[0]<b[0] for a,b in zip(music,music[1:]))
    edge=around_restart(r['wave_submissions'],music,tick,baseline['receiver_test']['restart_pcm_sha256'])
    writes=[t for t,k,hz,nbytes in r['wave'] if k==9 and (hz,nbytes)==(44100,4096)]
    assert len(writes)*4096==len(pcm) and writes==sorted(writes)
    i=next(i for i,t in enumerate(writes) if t>=tick+edge['waveout_begin'] and any(pcm[4096*i:4096*i+4096]))
    pos=i*1024
    gap=span(rows,pcm,bus,pos-1)
    assert gap['driver'][1]==pos+1
    stamps,partial,resumed=blocks(r['wave'],pcm,*gap['driver'],tick)
    assert resumed==writes[i]-tick
    signal=relay(pcm,gap,edge,baseline,stamps)
    lo,hi=gap['dma']
    assert bus[4*lo:4*hi]==bytes(4*(hi-lo)) and any(bus[4*hi:4*hi+4])
    # The first active sample must belong to the very same mixer
    # call that consumed the independently matched restart block.
    a,b,d,x,y=next(row for row in rows if row[0]<=pos+1<row[1])
    assert a+d<=hi<b+d and tick+resumed<=x[0]<=y[0]
    dma=transfer(r['bus']['events'],lo,hi,tick)
    assert y[0]<=tick+dma['transfer_tick'] and sum(dma['zero_frames_per_period'])==gap['dma_frames']
    result=dict(trial=n,receipt=sha256(raw).hexdigest(),decode_tick=music[3][0],
                first_active_write=resumed,driver_signal=signal,first_mix=x[0]-tick,
                uncovered_frames=gap['uncovered_frames'],**dma,**edge)
    if version==WAVE:
        assert r['mix_wave_only'] is True and 'full_mix_intervals' not in r and 'full_mix_indices' not in r
    if version==MIX:
        from check_a011_wave_boundary import mix_intervals
        intervals=mix_intervals(r)
        result['full_mix_submissions']=len(intervals)
        result['full_mix_elapsed_ticks']=[b-a for a,b in intervals]
    if version==R12:
        prior=reference('r12-'+n+('-dry' if tuner else '-stopped'))
        for key in ('trial','receipt','decode_tick','first_active_write','driver_signal',*edge):
            assert json.loads(json.dumps(result[key]))==prior[key],key
        earlier=prior['interruption']
        assert gap['driver']==earlier['driver'] and gap['dma']==earlier['dma']
        assert dma['zero_frames_per_period']==earlier.get('zero_frames_by_period',[earlier['dma_frames']])
    return result


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--paired'],['--paired-tuner'],['--full-mix'],['--full-mix-tuner'],['--mix-wave'],['--r13'],['--r13-tuner']):raise ValueError('fixed lab traces only')
    cases=[inspect(R12,False),inspect(R12,True)] if not sys.argv[1:] else [
        inspect(v,sys.argv[1].endswith('-tuner')) for v in (R12,R13 if sys.argv[1].startswith('--r13') else WAVE if sys.argv[1]=='--mix-wave' else MIX if sys.argv[1].startswith('--full-mix') else DRAINED)]
    print(json.dumps(dict(physical=False,synthetic=True,speaker_verified=False,
                          ticks_per_second=32768,cases=cases),indent=2,allow_nan=False))
