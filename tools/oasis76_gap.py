"""Offline time after the final observed PCM relief and video ACK in a header gap."""
import json
from pathlib import Path
from oasis66_ledger import ROW, ledger


def after_relief(rows, *, with_bounds=False):
    # Do not treat a dropped queue, a video continuation or a new START as recovery.
    summary = ledger(rows,rejoin=True)
    if summary['without_job'] or summary['discarded_before_stop'] or summary.get('preempted_before_enqueue'):
        raise ValueError('unaccounted or retired audio during playback')
    edges = [i for i,r in enumerate(rows) if r[2:4]==(95,3)]
    result = []
    for left,right in zip(edges,edges[1:]):
        if not rows[left][5]&2 or not rows[right][5]&1:
            continue
        relief = ack = None
        for i in range(left+1,right):
            r = rows[i]
            if r[2:4]==(91,4):
                relief = i if r[4]<8 else None
            if r[2:5]==(2,3,0x8004):
                ack = i
        if relief is None or ack is None:
            continue
        tail = max(ack,relief)
        if any((r[2:4]==(1,4) and r[4] in (0x8001,0x8002,9)) or r[2] in (85,86,90)
               for r in rows[tail+1:right]):
            continue
        segment = rows[tail+1:right]
        grants = [r[0] for r in segment if r[2:4]==(87,4)]
        if len(grants)<2:
            continue
        reads = [r[5] for r in segment if r[2:4]==(76,1)]
        def ms(a,b):
            return round((rows[b][0]-rows[a][0])/1e6,3)
        result.append(dict(gap_ms=ms(left,right),ack_ms=ms(left,ack),relief_ms=ms(left,relief),
                           tail_ms=ms(tail,right),guest_ms=round((rows[right][1]-rows[tail][1])/32.768,3),
                           reads=len(reads),read_bytes=sum(reads),
                           usb_errors=sum(r[2]==77 for r in segment),
                           music_data=sum(r[2:5]==(1,4,0) for r in segment),
                           grants=len(grants),max_grant_gap_ms=round(max(b-a for a,b in
                               zip([rows[tail][0]]+grants,grants+[rows[right][0]]))/1e6,3)))
        if with_bounds:
            result[-1]['bounds']=(tail,right)
    return result


if __name__=='__main__':
    import sys
    print(json.dumps(after_relief(list(ROW.iter_unpack(Path(sys.argv[1]).read_bytes())))))
