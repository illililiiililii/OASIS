"""Separate header wait, TLS ingest and continuation gaps across a full trace."""
from itertools import pairwise
import json
from pathlib import Path
from oasis68_join import ROW, video_frames
from oasis71_credit import reconcile


def intervals(rows):
    sessions = reconcile(rows)
    frames = video_frames(rows)
    groups = {}
    for left, right in pairwise(frames):
        ix, host, n, flags, first, end = left
        j, nxt, _, following, _, _ = right
        window = rows[ix+1:j]
        music = sum(r[2:5] == (1, 4, 0) for r in window)
        name = ('new' if following & 1 else 'continuation') + ('_music' if music else '_no_data')
        out = groups.setdefault(name, dict(count=0, over_1s=0, after_ack=0, overlapped=0))
        out['count'] += 1
        out['over_1s'] += int(nxt-host >= 10**9)
        out['overlapped'] += int(end > nxt)
        # Only attribute a local send to this video when its complete DATA and
        # the send can be paired in order, after this fragment's final TLS input.
        media = [r for r in window if r[2:4] == (1, 3)]
        acks = [r for r in window if r[2:5] == (2, 3, 0x8004)]
        proven = (flags & 2 and len(media) == len(acks) == 1 and media[0][4] == 0
                  and end <= media[0][0] <= acks[0][0] <= nxt
                  and all(s['peak'] <= 1 for s in sessions if s['channel'] == 3))
        out['after_ack'] += int(bool(proven))
        def ms(ns):
            return round(ns/1e6, 4)
        errors = sum(r[2]==77 for r in window)
        if nxt-host>=10**9 and not errors:
            out['long_clean']=out.get('long_clean',0)+1
            if end <= nxt and (nxt-end)*2>nxt-host:
                out['mostly_after']=out.get('mostly_after',0)+1
        if 'max_ms' not in out or out['max_ms'] < ms(nxt-host):
            # Non-overlapping split of wall time. Adjacent headers can be
            # buffered together before the preceding frame reaches CE.
            out.update(max_ms=ms(nxt-host), header=n, music=music,
                       before_tls=ms(min(first,nxt)-host),
                       within_tls=ms(min(end,nxt)-min(first,nxt)),
                       after_tls=ms(max(0,nxt-end)),
                       after_send=ms(nxt-acks[0][0]) if proven else None,
                       post_send_music=sum(r[0]>acks[0][0] and r[2:5]==(1,4,0)
                                           for r in window) if proven else None,
                       local_sends=len(acks),
                       since_last_local=ms(nxt-acks[-1][0]) if acks else None,
                       usb_exceptions=errors)
    return dict(headers=len(frames), pending_at_end=sum(s['pending'] for s in sessions),
                groups=groups)


if __name__=='__main__':
    import sys
    for arg in sys.argv[1:]:
        p=Path(arg)
        print(json.dumps(dict(tag=p.name, **intervals(list(ROW.iter_unpack(
            (p/'stages64.bin').read_bytes()))))))
