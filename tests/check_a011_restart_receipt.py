"""Locate the first restarted packet before and after the synthetic CE mixer."""
from hashlib import sha256
import json
import sys

from check_a011_controls import TRIALS,R12,summary,receipts
from check_a011_restart_blocks import blocks
from check_a011_rejoin_gap import measure
from check_a011_overlap import ROOT,TAG,TAGS,ROW,reference
from check89_pilot import clips,pin


def around_restart(rows,music,tick,expected):
    if not rows or not all(x['begin']<=x['end'] for x in rows):
        raise ValueError('unpaired write')
    if not all(x['end']<=y['begin'] for x,y in zip(rows,rows[1:])):
        raise ValueError('overlapping writes')
    relevant=[x for x in rows if tick<=x['begin']<music[8][0]+tick]
    assert relevant and relevant[0]['begin']>=tick+music[3][0]
    accepted=[x for x in relevant if not x['result']]
    if not accepted:raise ValueError('no accepted restart input')
    first=accepted[0]
    assert first['frames']==960 and first['nonzero'] and first['sha256']==expected
    return dict(waveout_begin=first['begin']-tick,waveout_end=first['end']-tick,
                writes=len(relevant),refusals=len(relevant)-len(accepted),
                first_submission_sha256=expected)


def inspect(n):
    if not __debug__ or n not in TRIALS[R12][1:]:raise ValueError('R12 synthetic test only')
    folder=ROOT/((TAGS[64] if n==TRIALS[R12][1] else TAG)+n)
    assert folder.resolve(strict=True)==folder
    raw=(folder/'closed89.json').read_bytes()
    r=json.loads(raw)
    assert r['renderer']==summary(receipts(R12))
    baseline=reference('r12-restart-input')
    assert r['pilot']['37']==pin(clips(37))==baseline['input_sha256']
    gap=measure(folder,r)
    tick=gap['restart']
    trace=(folder/'stages64.bin').read_bytes()
    assert sha256(trace).hexdigest()==r['stage_sha']
    music=[(u-tick,k,c) for _,u,k,ch,c,_,_,_ in ROW.iter_unpack(trace) if u>=tick and ch==4][:9]
    assert [(k,c) for dt,k,c in music]==[(1,32770),(1,32769)]+[(1,0),(11,4096),(2,32772)]*2+[(1,0)]
    assert all(a[0]<b[0] for a,b in zip(music,music[1:]))
    edge=around_restart(r['wave_submissions'],music,tick,baseline['receiver_test']['restart_pcm_sha256'])
    pcm=(folder/'pilot44100.pcm').read_bytes()
    assert r['wave_pcm']==[[44100,len(pcm),sha256(pcm).hexdigest()]]
    stamps,partial,resumed=blocks(r['wave'],pcm,*gap['driver'],tick)
    return dict(trial=n,physical=False,synthetic=True,clock=32768,receipt=sha256(raw).hexdigest(),
                speaker_verified=False,decode_tick=music[3][0],ack_tick=music[4][0],
                zero_writes_after=[t for t in stamps if t>=0],partial_frames=partial,
                first_active_write=resumed,dma_silent_frames=gap['dma_frames'],**edge)


if __name__=='__main__':
    if len(sys.argv)!=2:raise ValueError('one recorded R12 test required')
    print(json.dumps(inspect(sys.argv[1]),indent=2,allow_nan=False))
