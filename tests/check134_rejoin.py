"""Measure relative completion and return of focus. No sound-card or handset claim."""
from array import array
from hashlib import sha256
import json
import sys
from check127_display import ROOT,CANDIDATE,DOC,report,ms


def describe(name,result):
    folder=ROOT/(CANDIDATE+'PrimeScanSerial'+name)
    d=json.loads((folder/'closed89.json').read_bytes())
    s=result['candidate']['signal']
    assert d['external']==s['peer'] and d['tls'] and d['goodbye']
    # Preserve all failed reads, but distinguish startup from active guidance.
    rows=(folder/'test.serial.log').read_bytes().splitlines()
    focus=[(i,r) for i,r in enumerate(rows) if r.startswith(b'O95 focus ')]
    assert [r for _,r in focus]==[b'O95 focus media.',b'O95 focus combined.',b'O95 focus media.']
    errors=[i for i,r in enumerate(rows) if b'ReadDMA failed' in r]
    assert len(errors)==result['candidate']['failed_reads']
    before=sum(i<focus[1][0] for i in errors)
    during=sum(focus[1][0]<i<focus[2][0] for i in errors)
    origin=d['external']['prompt'][0][0]
    (startup,request,rejoin)=d['external']['decisions']
    assert (startup[:2],request[:2],rejoin[:2])==(['startup',6],['request',1],['rejoin',6])
    bus=(folder/'bus44100.pcm').read_bytes()
    assert sha256(bus).hexdigest()==s['dma']['sha256']==d['bus']['sha256']
    pcm=array('I',bus)
    assert pcm.itemsize==4 and sys.byteorder=='little'
    periods=[0]
    offset=0
    active=[]
    resets=[]
    previous=0
    for event in d['bus']['events']:
        tick=event[0]
        assert tick>=previous
        previous=tick
        if event[1] is None:
            resets.append(tick)
            periods.append(0)
            continue
        n=event[5]
        assert n>0 and event[1]<=tick and offset+n<=len(pcm)
        if any(pcm[offset:offset+n]):active.append(tick)
        periods[-1]+=n
        offset+=n
    assert len(pcm)==offset and periods==d['capture']['dma_periods'] and active
    assert request[2]<=origin<=active[0]<=active[-1] and rejoin[2]>=origin
    stop=origin+result['candidate']['stop']
    reset=next(t for t in resets if t>=active[-1])
    assert stop+(32768*240+999)//1000<=rejoin[2] and not d['capture']['reset_discard_bytes']
    assert s['peer']['automatic_resume_tested'] is False
    return dict(read_errors_before_during_after=[before,during,len(errors)-before-during],
                first_active_dma_ms=ms(active[0]-origin),last_active_dma_ms=ms(active[-1]-origin),
                stop_ms=ms(stop-origin),reset_ms=ms(reset-origin),rejoin_ms=ms(rejoin[2]-origin),
                last_active_to_rejoin_ms=ms(rejoin[2]-active[-1]),reset_to_rejoin_ms=ms(rejoin[2]-reset),
                active_batches=len(active),internal_zero_ms=s['post_dma']['internal_zero_ms'],
                signal_ms=s['post_dma']['span_ms'],max_ack_ms=max(r['total_ms'] for r in result['blocks']),
                max_video_gap_ms=result['candidate']['max_video_gap_ms'])


def compare(n):
    if not __debug__ or not n.isascii() or not n.isdecimal():raise ValueError('full checks required')
    control=report('2','serial')
    assert control==json.loads((DOC/'wave128-serial2.json').read_bytes())
    trial=report(n,'queue')
    assert [a[:2] for a in trial['candidate']['signal']['peer']['decisions']]==[
        a[:2] for a in control['candidate']['signal']['peer']['decisions']]
    return dict(physical=False,synthetic=True,actual_music=False,clock_hz=32768,
                serial8=describe('2',control),serial10=describe('Queue'+n,trial))


if __name__=='__main__':
    n,=sys.argv[1:]
    print(json.dumps(compare(n),indent=2))
