"""Evaluate a CPU-only snapshot variant against the corresponding audio queue."""
import json
import sys
from check135_edges import measure,report,DOC
from check136_profiles import PROFILES


def compare(n,variant):
    if not __debug__ or not n.isascii() or not n.isdecimal():raise ValueError('number required')
    label,nine=PROFILES[variant]
    control=report('1','nine' if nine else 'queue')
    trial=report(n,variant)
    suffix='QueueNine' if nine else 'Queue'
    old=measure(suffix+'1',control)
    saved=json.loads((DOC/'wave135-edges.json').read_bytes())
    assert saved['nine' if nine else 'ten']==old
    new=measure(suffix+variant+n,trial)
    for key in ('channels','video_au_digest','guide','video','goodbye','clock_hz'):
        assert control['candidate']['signal'][key]==trial['candidate']['signal'][key]
    assert control['matched']==trial['matched']==30
    for item in [control,trial]:
        assert item['candidate']['pending']==0 and item['candidate']['submitted']==12
    def stats(item):
        calls=item['present_calls']
        return dict(positive_present_count=sum(end>start for _,start,end,_ in calls),
                    cumulative_ms=round(sum(end-start for _,start,end,_ in calls),3),
                    during=item['candidate']['frames_during_guidance_tail'],
                    frame_span_ms=item['candidate']['first_last_video_ms'],
                    max_video_ack_ms=item['candidate']['max_video_ack_ms'])
    return dict(physical=False,synthetic=True,automatic_resume_tested=False,profile=label,
                slots=9 if nine else 10,equal_lcd=30,control=old,trial=new,
                control_video=stats(control),trial_video=stats(trial))


if __name__=='__main__':
    n,variant=sys.argv[1:]
    print(json.dumps(compare(n,variant),indent=2))
