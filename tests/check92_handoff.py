"""Measure CE video response versus the next AAC read in the paired synthetic run."""
from hashlib import sha256
import json
from statistics import median
import sys

from check89_credit import report, split
from check89_chain import verify
from check92_tail import ROOT, OUT, read, examine, reference
from oasis64_stages import ROW


def ticks_ms(n):
    return round(n*1000/32768,3)


def correlate(name,expected):
    if not __debug__ or not name.isalnum() or not name.startswith(('DirectPair','DrainPair')):
        raise ValueError('isolated paired CE ledger required')
    result=examine(name,expected)
    tag=result['tag']
    d=read(ROOT/tag/'closed89.json')
    raw=(ROOT/tag/'stages64.bin').read_bytes()
    assert sha256(raw).hexdigest()==d['stage_sha']
    assert report(tag)==read(OUT/f'{tag}-spans.json')
    marks=list(ROW.iter_unpack(raw))
    spans=split(d,marks)
    def channel(n):
        return [p for p in d['endpoint']['acked'] if p['code']==0 and p['channel']==n]
    video,audio=channel(3),channel(4)
    assert len(video)==42 and len(audio)==66
    for i,(v,s) in enumerate(zip(video,d['surfaces'],strict=True),1):
        assert s['ok'] and s['n']==i and s['tick']==v['ack'][0]
        assert v['ack'][0]-v['queued'][0]==d['ack'][i-1]['guest_ticks']
    # Index by wire order, starting at one. The PCM pilot numbers are separate.
    a,v=audio[37],video[36]
    first=a['fragments'][0]['first'][0]
    ack=v['ack'][0]
    timeline=spans[37][1]
    assert timeline[0]==a['fragments'][0]['final'][0] and timeline[-1]==a['ack'][0]
    rows=[(m[2],m[1]) for m in marks if m[3]==4 and m[6]==38 and m[2] in (74,78,79,11,72,73)]
    assert rows[:4]==list(zip((74,78,79,11),timeline[4:8],strict=True))
    point=a['queued'][0]
    assert point==[m[0] for m in d['ledger'] if m[1:4]==['tx',4,0]][37]
    assert [r[0] for r in d['ledger'] if r[1:4]==['rx',3,32772]][36]==ack
    drops=[r[0]-point for r in d['saf']['transitions'] if r[1]==0x3848 and r[-1]==5]
    linked=verify(tag)['linked'] if result['chain_passed'] else None
    if linked is not None:
        assert [r['block'] for r in linked]==result['gain_restarts']
    delta=dict(video37_queued=v['queued'][0]-point,video37_ack=ack-point,
               audio38_first_read=first-point,audio38_final_read=timeline[0]-point,
               audio38_ack=timeline[-1]-point)
    delta['stages']=[[kind,tick-point] for kind,tick in rows]
    wait=[p['fragments'][0]['first'][0]-p['queued'][0] for p in audio[33:43]]
    assert min(wait)>=0
    if name in ('DrainPair2','DirectPair1','DrainPairPage1'):
        assert point<ack<first<=timeline[0]<=timeline[4]<drops[1]+point<timeline[6]
        assert result['gain_restarts']==[39]
        if linked is not None:
            assert [m['dry_tick']-point for m in linked]==[drops[1]]
    return dict(name=name,digest=result['source'],chain_passed=result['chain_passed'],
                overlap=result['video_tx'],weak=result['gain_restarts'],video_ms=[p['ack_ms'] for p in d['ack'][32:]],
                first_read_ticks=wait,first_read_median_ms=ticks_ms(median(wait)),first_read38_ms=ticks_ms(wait[4]),
                waiting_for_video37_ms=ticks_ms(max(0,min(ack,first)-max(point,v['queued'][0]))),
                controller_empty_ticks=drops,relative_ticks=delta,linked=linked)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    expected=reference()
    data=[correlate(n,expected) for n in ('DrainPair2','DirectPair1','DrainPairPage1',*sys.argv[1:])]
    print(json.dumps(dict(hz=32768,runs=data),indent=2,allow_nan=False))
