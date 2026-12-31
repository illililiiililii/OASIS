"""Where do verified all-zero 44.1 kHz driver blocks fall around a music restart?"""
from hashlib import sha256
import json
import sys

from check_a011_overlap import ROOT,TAGS,ROW,reference
from check_a011_rejoin_gap import zeros


def blocks(events,pcm,left,right,restart):
    if not left<right or zeros(pcm,left)!=(left,right):
        raise ValueError('expected maximal silent interval')
    offset=0
    full=[]
    partial=0
    next_write=None
    for t,k,hz,n in events:
        if k!=9:continue
        assert hz==44100 and n==4096
        end=offset+n//4
        if offset<=right<end:
            next_write=t
        if left<=offset and end<=right:
            assert not any(pcm[offset*4:end*4])
            full.append(t)
        else:
            partial+=max(0,min(end,right)-max(offset,left))
        offset=end
    assert next_write and offset*4==len(pcm) and right-left==len(full)*1024+partial
    assert full==sorted(full) and all(t<next_write and t!=restart for t in full)
    return [t-restart for t in full],partial,next_write-restart


def analyze(n,pin,row):
    folder=ROOT/(TAGS[64]+n)
    assert folder.resolve(strict=True)==folder
    raw=(folder/'closed89.json').read_bytes()
    assert sha256(raw).hexdigest()==pin==reference('r'+('8' if n=='2154' else '11')+'-'+n+'-compare')['motion']['receipt']
    r=json.loads(raw)
    pcm=(folder/'pilot44100.pcm').read_bytes()
    assert r['wave_pcm']==[[44100,len(pcm),sha256(pcm).hexdigest()]]
    trace=(folder/'stages64.bin').read_bytes()
    assert sha256(trace).hexdigest()==r['stage_sha']
    t=row['restart']
    music=[(u-t,k,c,x) for _,u,k,ch,c,x,_,_ in ROW.iter_unpack(trace) if u>=t and ch==4][:9]
    assert [(k,c) for dt,k,c,x in music]==[(1,32770),(1,32769)]+[(1,0),(11,4096),(2,32772)]*2+[(1,0)]
    assert all(a[0]<b[0] for a,b in zip(music,music[1:]))
    ticks,partial,resumed=blocks(r['wave'],pcm,*row['driver'],t)
    before=[u for u in ticks if u<0]
    after=[u for u in ticks if u>0]
    assert len(after)==4 and music[3][0]<after[0]<=after[-1]<music[4][0]
    # R8 driver write follows the second ACK marker. R11 precedes it.
    assert music[6][0]<resumed<music[8][0]
    assert (resumed<music[7][0])==(n=='2184')
    assert row['dma_frames']==len(ticks)*1024+partial+row['uncovered_frames']+row['boundary_delta']
    return dict(trial=n,receipt=pin,stage_times=music,zero_write_ticks=ticks,
                full_blocks_before=len(before),full_blocks_after=len(after),
                partial_frames=partial,next_nonzero_block_tick=resumed,
                write_minus_second_ack_marker=resumed-music[7][0],
                mixer_uncovered_frames=row['uncovered_frames'],boundary_delta=row['boundary_delta'],
                dma_silent_frames=row['dma_frames'])


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed virtual menu trials only')
    a=reference('r8-rejoin-zeros')['cases'][0]
    b=reference('r11-2184-overlap')
    assert a['trial']=='2154' and b['cases'][0]['trial']=='2184'
    return dict(physical=False,synthetic=True,exact_screen_pass=False,frequency=44100,
                units='ticks from peer restart, 32768 Hz',cases=[
                analyze('2154',a['closed'],a),analyze('2184',b['cases'][0]['closed'],b['rejoin'])])


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
