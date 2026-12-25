"""Bound redundant copies on a past USB trace without inventing prefetch demand."""
from collections import Counter
from oasis81_in import ROW, video_frames, partition


def estimate(rows,start,stop):
    expected=partition(rows,start,stop)['counts']
    stats=Counter()
    capacity=None
    for i,(_,_,kind,ch,a,b,_,_) in enumerate(rows[:stop]):
        if ch!=1:
            continue
        if kind==64:
            capacity=b
        elif kind==65 and i>=start:
            if capacity is None or a>b or (not capacity and b!=512):
                raise ValueError('missing capacity or non-packet prefetch')
            stats['bytes']+=a
            stats['returns']+=1
            if capacity:
                suffix=max(a-capacity,0)
                if suffix and b!=512:
                    raise ValueError('unexpected overread')
                if suffix:
                    stats['split']+=1
                    stats['saved_min']+=suffix
            else:
                stats['prefetch']+=1
                # The following consumer takes at least one byte on successful reads.
                stats['unknown_max']+=max(a-1,0)
            capacity=None
    if stats['returns']!=expected['ce_returns'] or stats['bytes']!=expected['bytes']:
        raise ValueError('ledger mismatch')
    stats['saved_max']=stats['saved_min']+stats['unknown_max']
    return dict(stats)


if __name__=='__main__':
    from pathlib import Path
    import sys
    rows=list(ROW.iter_unpack(Path(sys.argv[1]).read_bytes()))
    frames=video_frames(rows)
    a,b=max(zip(frames,frames[1:]),key=lambda pair:pair[1][1]-pair[0][1])
    print(a[2],b[2],estimate(rows,a[0],b[0]))
