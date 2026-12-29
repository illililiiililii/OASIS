"""Inspect rejected trials as failures. Never issue a gate report for them."""
from hashlib import sha256
from statistics import median
import json
from check89_extent import ROOT
from check89_pilot import clips
from check89_closed import credits, audit
from check89_rounds import compute


def result(n):
    if not __debug__ or n not in (901,905,907):
        raise ValueError('isolated 90 PC runs only')
    tag = 'mtls89p' + str(n)
    raw = (ROOT/tag/'closed89.json').read_bytes()
    r = json.loads(raw)
    assert r['kind'] == {901:'retire', 905:'inline90', 907:'fair90'}[n]
    assert r['tls'] and r['goodbye'] and r['exit_seen'] and r['restart']
    assert r['audio_sent'] == 66 and r['guide'] == 12 and len(r['ack']) == r['frames'] == 42
    spans = credits(r['ledger'], {k:list(map(len,clips(k))) for k in (36,37)})
    sent = [t for t,d,c,o,size in r['ledger'] if d=='tx' and c==3 and o==0]
    concurrent = [sum(spans[k]['first'] <= t <= spans[k]['last'] for t in sent) for k in (36,37,45)]
    if all(concurrent):
        assert n == 901 and audit(tag)['digest'] == sha256(raw).hexdigest()
        status = 'baseline'
    else:
        assert n != 901 and concurrent[-1] == 0
        status = 'REJECT: no video sent during guidance session 45'
    rounds = compute(r)['all']
    return dict(tag=tag, source=sha256(raw).hexdigest(), kind=r['kind'], verdict=status,
                concurrent_36_37_45=concurrent, av_ticks=rounds['ticks'], ratio=rounds['guest_wall_ratio'],
                media_ratio=rounds['media_guest_ratio'], wall_seconds=round(r['elapsed'],3),
                cpu_seconds=round(r['cpu_ns']/1e9,3), video_frames=len(sent),
                video_ack_ms_max=round(max(a['ack_ms'] for a in r['ack']),3),
                video_ack_ms_median=round(median(a['ack_ms'] for a in r['ack']),3),
                video_ack_ticks=sum(a['guest_ticks'] for a in r['ack']),
                aac=r['audio_sent'], guidance=r['guide'], goodbye=r['goodbye'])


if __name__ == '__main__':
    print(json.dumps([result(n) for n in (901,905,907)], indent=2))
