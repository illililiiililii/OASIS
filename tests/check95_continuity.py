"""Compare observed endpoint gaps to meter cadence. Do not infer acoustic output."""
from itertools import accumulate,pairwise
import json
from statistics import median

from check95_hour import WORK,ledger,calculate,read

def measured(rows):
    for row in rows:
        start=round(row['begin']*1e6)
        for dt,flags in zip(accumulate(row['spacing_us'],initial=0),row['states'],strict=True):
            yield start+dt,flags


def continuity(samples):
    # Do not silently join two different routes, bridge a skipped read, or
    # count the inactive periods before/after guidance as a dropout.
    if not samples or any(x[0]>=y[0] for x,y in pairwise(samples)):
        raise ValueError('monotonic observations required')
    indices=[i for i,(_,bits) in enumerate(samples) if bits&2]
    if len(indices)<2:
        raise ValueError('no CE observation')
    segment=samples[indices[0]:indices[-1]+1]
    if any(bits&1 for _,bits in segment):
        raise ValueError('overlapping BT activity')
    times=[t for t,_ in segment]
    between=[b-a for a,b in pairwise(times)]
    hits=[i for i,(_,bits) in enumerate(segment) if bits&4]
    if len(hits)<2:
        raise ValueError('insufficient endpoint observations')
    gaps=[]
    for a,b in pairwise(hits):
        if b==a+1:
            continue
        missing=segment[a+1:b]
        gaps.append(dict(span_ms=(times[b]-times[a])/1000,absent=len(missing),
                         absent_span_ms=(times[b-1]-times[a+1])/1000,
                         ce_only=sum(flags==2 for _,flags in missing),
                         max_poll_ms=max(between[a:b])/1000))
    shifts=[]
    for shift in range(-6,7):
        shifts.append(sum(bool(bits&2) and 0<=i+shift<len(segment) and bool(segment[i+shift][1]&4)
                          for i,(_,bits) in enumerate(segment)))
    return dict(span_ms=(times[-1]-times[0])/1000,reads=len(segment),ce=len(indices),
                endpoint=len(hits),simultaneous=shifts[6],overlap_by_sample_offset=shifts,
                median_poll_ms=median(between)/1000,max_poll_ms=max(between)/1000,
                gaps=len(gaps),gaps_over_100ms=sum(r['absent_span_ms']>=100 for r in gaps),
                longest=max(gaps,key=lambda r:r['span_ms'],default=None))


def capture(period,live):
    if not __debug__:
        raise ValueError('checks required')
    header,*rows=read(WORK,f'periods{period}')
    source=ledger(live)
    summary=calculate(header,rows,source)
    samples=list(measured(rows))
    assert len(samples)==summary['readings']
    detail=continuity(samples)
    assert detail['ce']==summary['totals']['ce'] and detail['simultaneous']==summary['totals']['ce_out']
    assert max(detail['overlap_by_sample_offset'])<=detail['endpoint']
    start,end=[source[t] for t in summary['guest']]
    media,guide,played,errors=[int(y-x) for x,y in zip(start[14:],end[14:],strict=True)]
    assert not errors and media%4==guide%4==0 and media+guide>0 and played>0
    return dict(guest=live,period=period,endpoint_period_ms=header['default_100ns']/10000,
                observations=detail,whole_window=dict(seconds=summary['seconds'],media_bytes=media,
                guide_bytes=guide,host_blocks=played,host_block_ms=20,output_errors=errors),
                acoustic_measurement=False)


def report():
    first=capture(3,16)
    second=capture(5,17)
    for row,ce,paired in ((first,242,95),(second,319,106)):
        item=row['observations']
        assert item['ce']==ce and item['endpoint']==item['simultaneous']==paired
        assert item['longest']['absent_span_ms']>item['max_poll_ms']
    return dict(offsets=list(range(-6,7)),cases=[first,second])


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
