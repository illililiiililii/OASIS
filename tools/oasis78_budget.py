"""Exclusive timing on a musical, reconciled gap. No extrapolation to actual HW."""
import json
from collections import Counter
from pathlib import Path
from oasis76_gap import after_relief, ROW
from oasis69_overlap import overlap

PAIRS={75:76,66:67,78:79,72:73,70:71}
CLOSE={v:k for k,v in PAIRS.items()}


def budget(rows,*,last_open_read=False):
    # Boundaries must be inside the same session. No estimates across open intervals.
    state=set()
    wall,guest=Counter(),Counter()
    incoming=None
    for prev,cur in zip(rows,rows[1:]):
        kind,ch=prev[2:4]
        if kind==77:raise ValueError('backend exception')
        if kind==75 and ch==1 and len(prev)==8:
            incoming=prev[7]
        if kind==76 and ch==1 and len(prev)==8:
            if prev[7]!=incoming:raise ValueError('different USB IN')
            incoming=None
        if kind in PAIRS:
            if (kind,ch) in state:raise ValueError('nested')
            state.add((kind,ch))
        if kind in CLOSE:
            key=CLOSE[kind],ch
            if key not in state:raise ValueError('orphan')
            state.remove(key)
        # Attribute overlapping wall time once. A wait can enclose an entire
        # backend call and the CE scheduler can run AAC during a pending IN.
        if (78,4) in state:category='lc_decode'
        elif (72,4) in state:category='wave'
        elif (70,4) in state:category='music_ack_cipher'
        elif (75,1) in state:category='host_read'
        elif (75,2) in state:category='host_write'
        elif (66,1) in state:category='guest_in_wait'
        elif (66,2) in state:category='guest_out_wait'
        else:category='other'
        ns,ticks=cur[0]-prev[0],cur[1]-prev[1]
        if min(ns,ticks)<0:raise ValueError('clock')
        wall[category]+=ns
        guest[category]+=ticks
    if last_open_read and state=={(75,1)}:
        state.clear()
    if state or min(sum(wall.values()),sum(guest.values()))<=0:
        raise ValueError('open interval')
    def pct(count):
        return {k:round(v*100/sum(count.values()),3) for k,v in count.items()}
    return dict(host_pct=pct(wall),guest_pct=pct(guest),
                ms=round(sum(wall.values())/1e6,3),ticks=sum(guest.values()))


def analyze(rows,workers):
    overlap(rows,workers)
    for gap in after_relief(rows,with_bounds=True):
        if gap['tail_ms']<32000:continue
        a,b=gap['bounds']
        if gap['usb_errors']:raise ValueError('failed USB')
        segment=rows[a:b+1]
        counts=Counter((r[2],r[3]) for r in segment)
        clipped=(b+1<len(rows) and rows[b+1][2:4]==(76,1) and rows[b+1][7]==rows[b][7]
                 and rows[b+1][0]>=rows[b][0] and counts[75,1]==counts[76,1]+1)
        if any(counts[k,ch]!=counts[v,ch]+int(clipped and (k,ch)==(75,1)) for k,v in PAIRS.items() for ch in (1,2,4)):
            raise ValueError('incomplete pairs')
        if clipped and next(r[7] for r in reversed(segment) if r[2:4]==(75,1))!=rows[b+1][7]:
            raise ValueError('different final USB IN')
        stats=budget(segment,last_open_read=clipped)
        jobs=[r[5] for r in segment if r[2:4]==(78,4)]
        stats.update(jobs=len(jobs),shortest=min(jobs),longest=max(jobs))
        stats['clipped_read']=clipped
        stats.update(music_data=gap['music_data'],grants=gap['grants'],
                     grants_per_guest_s=round(gap['grants']*32768/stats['ticks'],3),
                     data_per_guest_s=round(gap['music_data']*32768/stats['ticks'],3),
                     worker_ns=sum(max(0,min(rows[b][0],end)-max(rows[a][0],begin))
                                   for begin,end in workers))
        yield stats


if __name__=='__main__':
    import sys
    p=Path(sys.argv[1])
    print(json.dumps(list(analyze(list(ROW.iter_unpack((p/'stages64.bin').read_bytes())),
                                  json.loads((p/'worker69.json').read_bytes())))))
