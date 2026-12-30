"""Equal content, scheduled concurrently or withheld at the synthetic sender."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from check104_signal import audit


def run(n):
    active=audit(n)
    control=audit(n,control=True)
    data=(Path(__file__).resolve().parents[1]/
          'docs/research/gd13my-hardware-acceleration/oasis91/guide104-active.json').read_bytes()
    ref=json.loads(data)
    assert active==ref
    for key in ('video_au_digest','channels','clock_hz','guide','video','goodbye'):
        assert active[key]==control[key]
    assert [m[:2] for m in active['peer']['decisions']]==[m[:2] for m in control['peer']['decisions']]
    def fields(item):
        def ms(v):
            return round(v*1000/item['clock_hz'],3)
        def bounds(key):
            stats=[ms(block[key]) for block in item['guide_intervals']]
            return [min(stats),max(stats)]
        return dict(queued_ms=bounds('queue'),transfer_ms=bounds('transfer'),
                    return_ms=bounds('return'),ack_ms=bounds('total'),
                    span_ms=item['post_dma']['span_ms'],
                    silence_ms=item['post_dma']['internal_zero_ms'],
                    waveout_silence_ms=item['waveout']['internal_zero_ms'])
    return dict(active_sha256=sha256(data.replace(b'\r\n',b'\n')).hexdigest(),
                with_video=fields(active),without_concurrent_video=fields(control),
                control=control)


if __name__=='__main__':
    n,=sys.argv[1:]
    print(json.dumps(run(n),indent=2))
