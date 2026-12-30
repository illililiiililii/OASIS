"""Require the same active peer, video content, LCD and acknowledgement conditions."""
from pathlib import Path
import json
from statistics import median
import sys

from check104_signal import audit
from check100_trace import ROOT
from check104_external import TAG


def grade(trace,report):
    times=[p['guest_ticks'] for p in trace['ack']]
    windows=[p['tick'] for p in trace['surfaces']]
    assert len(windows)==30 and all(a<b for a,b in zip(windows,windows[1:]))
    def ms(t):
        return round(t*1000/32768,3)
    def span(name):
        numbers=[p[name] for p in report['guide_intervals']]
        return list(map(ms,(min(numbers),median(numbers),max(numbers))))
    return dict(queue_ms=span('queue'),transfer_ms=span('transfer'),return_ms=span('return'),
                total_ms=span('total'),prompt_span_ms=report['post_dma']['span_ms'],
                waveout_zero_ms=report['waveout']['internal_zero_ms'],
                dma_zero_ms=report['dma']['internal_zero_ms'],
                output_zero_ms=report['post_dma']['internal_zero_ms'],
                frames_during_guidance_tail=report['video_during_prompt_and_tail'],
                first_last_video_ms=ms(windows[-1]-windows[0]),
                max_video_gap_ms=ms(max(b-a for a,b in zip(windows,windows[1:]))),
                max_video_ack_ms=ms(max(times)))


def compare(n,worker='Worker',*,waiting=False):
    doc=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'
    reference=audit('1')
    assert reference==json.loads((doc/'guide104-active.json').read_bytes())
    candidate=audit(n,worker=worker,waiting=waiting)
    for key in ('video_au_digest','channels','clock_hz','guide','video','goodbye'):
        assert candidate[key]==reference[key]
    assert [d[:2] for d in reference['peer']['decisions']]==[d[:2] for d in candidate['peer']['decisions']]
    def summary(suffix):
        return json.loads((ROOT/(TAG+suffix)/'closed89.json').read_bytes())
    prior=summary('1')
    current=summary(('Wait' if waiting else '')+(worker or '')+n)
    for key in ('surfaces','navi'):
        def hashes(d):
            if key=='surfaces':
                return [s['sha256'] for s in d[key]]
            return [e['image'] for e in d[key]['events']]
        assert hashes(prior)==hashes(current),key
    result=dict(physical=False,synthetic=True,profile=worker,matching_frames=30,
                reference=grade(prior,reference),worker=grade(current,candidate),
                signal=candidate)
    if waiting:
        result['idle_requests']=current['idle_requests']
        result['pending_at_exit']=current['pending_at_exit']
    return result


if __name__=='__main__':
    print(json.dumps(compare(*sys.argv[1:]),indent=2))
