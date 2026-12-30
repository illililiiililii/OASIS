"""Separate the final scheduled nonzero sample from the observed DMA batch.
No individual sample timestamp is observed. Keep the batch metric unchanged.
"""
from array import array
from hashlib import sha256
import json
import sys
from check134_rejoin import ROOT,CANDIDATE,DOC,describe,report,ms
from gd13my_guest_audio import MCBSP_RATE

HZ=32768


def onset(events,pcm,rate):
    """Reconstruct only complete, paired, time-ordered .061 descriptors."""
    assert rate==44100 and pcm.itemsize==4 and sys.byteorder=='little'
    offset=0
    half=None
    pairs=0
    last=None
    previous_end=None
    for e in events:
        observed,due=e[:2]
        if due is None:
            assert half is None and len(e)==2
            previous_end=None
            continue
        assert len(e)==10 and observed>=due and e[5]==2080
        if half is None:
            assert e[4]==0
            half=e
            continue
        n=e[5]
        length=2*n
        duration=(length*HZ+rate-1)//rate
        start=due-duration
        assert e[4]==n and e[2]==half[2] and e[3]==half[3]+4*n
        assert half[1]==start+duration//2 and half[0]<=observed
        assert previous_end is None or start==previous_end
        assert offset+length<=len(pcm)
        for i in range(length-1,-1,-1):
            if pcm[offset+i]:
                # Bound the nominal end with both anchors. The model rounds
                # descriptor duration up once, not once per stereo frame.
                low=start+(i+1)*HZ//rate
                high=due-(length-1-i)*HZ//rate
                assert 0<=high-low<=2
                event=half if i<n else e
                last=(offset+i,event[0],event[1],low,high,n-1-i%n)
                break
        pairs+=1
        previous_end=due
        half=None
        offset+=length
    assert half is None and last and pairs and offset==len(pcm)
    index,observed,due,low,high,zeros=last
    assert observed>=due and high<=due+1 and not any(pcm[index+1:])
    return pairs,index,observed,due,low,high,zeros


def measure(suffix,proof):
    case=describe(suffix,proof)
    folder=ROOT/(CANDIDATE+'PrimeScanSerial'+suffix)
    d=json.loads((folder/'closed89.json').read_bytes())
    assert d['external']['physical'] is False and d['external']['automatic_resume_tested'] is False
    bus=(folder/'bus44100.pcm').read_bytes()
    signal=proof['candidate']['signal']
    assert sha256(bus).hexdigest()==signal['dma']['sha256'] and signal['clock_hz']==HZ
    assert len(bus)==d['capture']['dma_guidance_bytes']
    pairs,index,tick,due,lo,hi,zeros=onset(d['bus']['events'],array('I',bus),MCBSP_RATE)
    origin=d['external']['prompt'][0][0]
    rejoin=d['external']['decisions'][-1][2]
    assert case['last_active_to_rejoin_ms']==ms(rejoin-tick)
    return dict(**case,descriptor_count=pairs,zero_based_last_frame=index,
                trailing_silent_frames_in_batch=zeros,completion_poll_lag_ms=ms(tick-due),
                model_signal_end_ms=[ms(lo-origin),ms(hi-origin)],
                model_end_to_rejoin_ms=[ms(rejoin-hi),ms(rejoin-lo)],
                dma_span_ms=signal['dma']['span_ms'],waveout_zero_ms=proof['candidate']['waveout_zero_ms'])


def comparison(n=None):
    if not __debug__:raise ValueError('full checks required')
    result=dict(synthetic=True,physical=False,measured_speaker=False,hz=HZ,rate=MCBSP_RATE)
    for key,suffix,filename in [('eight','2','wave128-serial2'),('ten','Queue1','wave132-queue1')]:
        saved=json.loads((DOC/(filename+'.json')).read_bytes())
        result[key]=measure(suffix,saved)
        original=json.loads((DOC/'wave134-rejoin.json').read_bytes())['serial8' if key=='eight' else 'serial10']
        assert all(result[key][k]==v for k,v in original.items())
    if n is not None:
        if not n.isascii() or not n.isdecimal():raise ValueError('numbered trial required')
        result['nine']=measure('QueueNine'+n,report(n,'nine'))
    return result


if __name__=='__main__':
    print(json.dumps(comparison(*sys.argv[1:]),indent=2))
