"""Diagnose every gain restart in the two R8 mixed CE recordings.
Keep failures of the original one-percent approximation visible on both channels.
"""
from array import array
from hashlib import sha256
import json
import sys

from check_a011_overlap import ROOT,TAG,TAGS,reference
from check_a011_onset import verified_mixer_blocks,model_window,capture


def measure(folder,expected):
    raw=(folder/'closed89.json').read_bytes()
    assert sha256(raw).hexdigest()==expected['closed']
    r=json.loads(raw)
    blocks,(pcm,bus,sink)=capture(folder,r)
    assert blocks==expected['dma_count'] and len(bus)==expected['bytes']
    assert sha256(sink).hexdigest()==expected['signal']['pcm_sha256']
    assert r['capture']['stock_media_level']==15
    rows=list(verified_mixer_blocks(r,pcm,bus))
    assert len(rows)*2==len(r['saf']['edges'])
    assert rows[0][0]==0 and rows[-1][1]*4==len(pcm)
    assert rows[-1][-1][9:13]==[5,2048,0,0]
    assert all(a[1]==b[0] for a,b in zip(rows,rows[1:]))
    stop,=[t for t,d,ch,op,n in r['ledger'] if (d,ch,op)==('tx',6,32770)]
    media=[(t,op) for t,d,ch,op,n in r['ledger'] if d=='tx' and ch==4]
    switches=[t for (t,op),(t2,op2),(t3,op3) in zip(media,media[1:],media[2:])
              if t>stop and (op,op2,op3)==(32770,32769,0) and t==t2==t3]
    restart,=switches
    writes=[t for t,op,hz,n in r['wave'] if op==9 and hz==44100]
    before=max(t for t in writes if t<restart)
    after=min(t for t in writes if t>=restart)
    def ms(t):return round(t*1000/32768,3)
    rejoin=dict(tick=restart,after_guide_stop_ms=ms(restart-stop),
                write_gap_ms=ms(after-before),first_write_ms=ms(after-restart))
    audio=array('h',pcm)
    dma=array('h',bus)
    ramps=[]
    for i,(lo,hi,offset,x,y) in enumerate(rows):
        if x[9]!=2 or y[9]!=4:continue
        assert x[10]==y[10]==1 and y[11]<0
        origin=hi-y[11]-1
        start=next(n for n in range(lo,hi) if audio[2*n] or audio[2*n+1])
        end=start+4096
        interval=[a for a in rows[i:] if a[0]<end]
        assert interval[-1][1]>=end and interval[-1][4][9:11]==[5,2048]
        assert start<origin<origin+2048<end
        for a,b,d,u,v in interval[1:]:
            assert d==offset and u[10]==max(1,min(2048,a-origin))
            assert v[10]==max(1,min(2048,b-origin))
        assert 0<=start+offset+1 and end+offset+1<=len(dma)//2
        result=[]
        for channel in (0,1):
            src=audio[channel::2]
            dst=dma[channel::2][offset+1:]
            parts=[]
            for a,b in ((start,origin),(origin,origin+2048),(origin+2048,end)):
                error,metrics=model_window(src,dst,a,b,origin)
                parts.append(dict(**metrics,within_one_percent=error<.01,
                                  clipped_input=sum(abs(t)>=32767 for t in src[a:b])))
            result.append(parts)
        ramps.append(dict(tick=x[0],after_stop=x[0]>stop,offset=offset+1,
                          held_frames=origin-start,onset_ms=round((origin+2048-start)/44.1,3),
                          left=result[0],right=result[1]))
    return dict(trial=expected['trial'],closed=expected['closed'],stop=stop,
                verified_pairs=len(rows),rejoin=rejoin,ramps=ramps)


def review():
    if not __debug__ or sys.byteorder!='little':raise ValueError('checked CE capture required')
    previous=reference('r8-overlap')
    assert previous['synthetic'] and not previous['physical']
    assert [x['trial'] for x in previous['cases']]==['2154','2156']
    cases=[measure(ROOT/(tag+c['trial']),c) for tag,c in zip((TAGS[64],TAG),previous['cases'],strict=True)]
    assert [[x['after_stop'] for x in c['ramps']] for c in cases]==[[False,True],[False]]
    first,second=[c['ramps'][0] for c in cases]
    assert all(first[k]==second[k] for k in ('left','right','offset','onset_ms','held_frames'))
    return dict(physical=False,synthetic=True,cases=cases)


if __name__=='__main__':
    print(json.dumps(review(),indent=2,allow_nan=False))
