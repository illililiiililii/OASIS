"""Locate interior digital silence in the original, unmodified 44.1 kHz driver stream."""
import json
import struct
import sys
from itertools import groupby
from check199_capture import ROOT,tag_for,audit
from check199_landmarks import review


def locate(raw,wave,ledger,prompts):
    blocks=[(t,n) for t,op,hz,n in wave if op==9 and hz==44100]
    assert blocks and all(n==4096 for t,n in blocks) and len(raw)==len(blocks)*4096
    assert all(a[0]<=b[0] for a,b in zip(blocks,blocks[1:]))
    replies={ch:[t for t,d,c,op,_ in ledger if d=='rx' and ch==c and op==0x8004] for ch in (3,6)}
    assert len(replies[3])==30 and len(prompts)==len(replies[6])==12
    assert all(a[0]<=b for a,b in zip(prompts,replies[6]))
    cursor=0
    first=None
    gaps=[]
    prior=0
    for silent,items in groupby(struct.iter_unpack('<hh',raw),lambda frame:frame==(0,0)):
        n=sum(1 for _ in items)
        if first is None and not silent:first=cursor
        if silent and first is not None and (cursor+n)*4<len(raw) and n>4:
            tick=blocks[cursor//1024][0]
            # Driver log timestamps describe the 1024-frame buffer, not DAC time.
            gaps.append(dict(start=cursor,frames=n,buffer_tick=tick,
                             elapsed_ms=round((cursor-first)*1000/44100,3),
                             guide_sent=sum(p[0]<=tick for p in prompts),
                             guide_ack=sum(t<=tick for t in replies[6]),
                             video_ack=sum(t<=tick for t in replies[3]),
                             next_signal_frame_in_block=(cursor+n)%1024))
            prior+=n
        cursor+=n
    assert first is not None
    return dict(first_nonzero=first,interior_over_four_frames=gaps,total_gap_frames=prior,
                credit_ticks=[b-a for a,b in zip(replies[6],replies[6][1:])])


def report(profile,n):
    assert __debug__ and profile in ('Route205Packet','Cadence206Packet')
    root=ROOT/tag_for(profile,n)
    data=json.loads((root/'closed89.json').read_bytes())
    result=audit(profile,n)
    assert result['writes'] is None and not result['physical'] and result['goodbye']
    result['driver_timing']=locate((root/'pilot44100.pcm').read_bytes(),data['wave'],
                                   data['ledger'],data['external']['prompt'])
    result['markers']={k:{name:m[name] for name in ('rate','found','missing','ambiguous','out_of_order')}
                       for k,m in review(profile,n).items()}
    return result


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enabled checks required')
    print(json.dumps(report(*sys.argv[1:]),indent=2))
