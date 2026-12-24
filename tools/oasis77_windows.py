"""Nonoverlapping fixed host-time windows inside reconciled video gaps."""
from pathlib import Path
from statistics import correlation, median
import json
import sys
from oasis76_gap import after_relief, ROW


def windows(rows, seconds):
    if seconds<=0 or not rows or any(a[0]>b[0] or a[1]>b[1] for a,b in zip(rows,rows[1:])):
        raise ValueError('invalid clock')
    span=seconds*10**9
    i=0
    blocks=[]
    for start in range(rows[0][0],rows[-1][0]-span+1,span):
        left=i
        while rows[i][0]<start+span:i+=1
        chunk=rows[left:i]
        if not chunk or rows[i][0]-chunk[0][0] < span*0.9:
            raise ValueError('sparse timeline')
        if max(chunk[0][0]-start,rows[i][0]-start-span)>span/10:
            raise ValueError('window edge undersampled')
        blocks.append(dict(
            speed=(rows[i][1]-chunk[0][1])*1e9/32768/(rows[i][0]-chunk[0][0]),
            packets=sum(t[2:5]==(1,4,0) for t in chunk)/seconds,
            grants=sum(t[2:4]==(87,4) for t in chunk)/seconds,
            reads=sum(t[2:4]==(76,1) for t in chunk)/seconds,
            ack=sum(t[2:5]==(2,4,0x8004) for t in chunk)/seconds))
    return blocks


def summarize(rows):
    result=[]
    for gap in after_relief(rows,with_bounds=True):
        lo,hi=gap.pop('bounds')
        if gap['tail_ms']<32000:continue
        for seconds in (2,4,8):
            data=windows(rows[lo:hi+1],seconds)
            speed=[r['speed'] for r in data]
            stats={}
            for key in data[0]:
                series=[r[key] for r in data]
                stats[key]=[round(v,4) for v in (min(series),median(series),max(series))]
                if key!='speed':
                    stats[key].append(round(correlation(speed,series),4)
                                      if len(set(series))>1 and len(set(speed))>1 else None)
            result.append(dict(seconds=seconds,n=len(data),gap_ms=gap['tail_ms'],stats=stats))
    return result


if __name__=='__main__':
    print(json.dumps(summarize(list(ROW.iter_unpack(Path(sys.argv[1]).read_bytes())))))
