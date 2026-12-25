"""Partition a clean video-header gap using existing, ordered stage64 IN markers."""
from collections import Counter
from oasis68_join import ROW, video_frames


def partition(rows, start, stop):
    if not 0 <= start < stop < len(rows) or rows[start][0]>=rows[stop][0]:
        raise ValueError('unbounded window')
    phase=None
    decoder=None
    totals=Counter()
    overlap=Counter()
    counts=Counter()
    prev=0
    request=None
    host_id=None
    prefetch=False
    # Include preceding state. A host header can fall *inside* a backend read.
    for i,(now,_,kind,ch,a,b,_,ident) in enumerate(rows):
        if now<prev:
            raise ValueError('clock')
        if i>start:
            if not phase:
                raise ValueError('missing phase')
            totals[phase]+=now-prev
            if decoder is not None:
                overlap[phase]+=now-prev
        if i==stop:
            break
        prev=now
        if ch==4 and kind==78:
            if decoder is not None:
                raise ValueError('two LC starts')
            decoder=a
        if ch==4 and kind==79:
            if decoder!=a:
                raise ValueError('unpaired LC')
            decoder=None
        if ch!=1 or kind not in (64,65,75,76,77):
            continue
        if kind==64:
            if request is not None or host_id is not None:
                raise ValueError('nested IN')
            request=a
            prefetch=b==0
            phase='submit'
        elif kind==75:
            if host_id is not None or (i>=start and request is None):
                raise ValueError('host overlap')
            host_id=ident
            phase='backend'
        elif kind in (76,77):
            if ident!=host_id or (i>=start and kind==77):
                raise ValueError('missing or failed host read')
            host_id=None
            phase='prefetched' if prefetch else 'bridge'
            if i>=start:
                counts['host_returns']+=1
        else:
            if request!=b or host_id is not None or not request or a>request:
                raise ValueError('invalid CE completion')
            request=None
            prefetch=False
            phase='between'
            if i>=start:
                counts['ce_returns']+=1
                counts['bytes']+=a
    if sum(totals.values())!=rows[stop][0]-rows[start][0]:
        raise ValueError('incomplete interval')
    return dict(ns=dict(totals),lc_wall_ns=dict(overlap),counts=dict(counts))


if __name__=='__main__':
    from pathlib import Path
    import sys
    rows=list(ROW.iter_unpack(Path(sys.argv[1]).read_bytes()))
    frames=video_frames(rows)
    left,right=max(zip(frames,frames[1:]),key=lambda p:p[1][1]-p[0][1])
    print(left[2],right[2],partition(rows,left[0],right[0]))
