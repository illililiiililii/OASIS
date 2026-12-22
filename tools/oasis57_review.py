"""Offline counters for controlled taps, censored at external interventions.
A post-tap DATA is not proof of causality. No claim from passive stillness.
"""
from ast import literal_eval
from pathlib import Path
import json
import sys


def review(lines):
    report = literal_eval(next(row[13:] for row in reversed(lines) if row.startswith('AAP counters ')))
    events = literal_eval(next(row[11:] for row in lines if row.startswith('timeline50 ')))
    if not report['bound'] or report['headers'][1] or not events:
        raise ValueError('missing coverage')
    if any(a[1] > b[1] or a[6] > b[6] or a[7] > b[7] for a,b in zip(events, events[1:])):
        raise ValueError('discontinuous timeline')
    limits = [int(row.split()[-1]) for row in lines if row.startswith(
        ('rear ', 'clear ', 'operator nav ', 'operator radio ', 'operator end '))]
    gaps = []
    for i, start in enumerate(events):
        if start[2:5] != [7,1,3]:
            continue
        limit = min((t for t in limits if t > start[1]), default=events[-1][1]+1)
        end, cause = start, 'end'
        for event in events[i+1:]:
            if event[1] >= limit or event[2] == 7:
                cause = 'interruption'
                break
            end = event
            if end[2:5] == [1,3,0]:
                cause = 'data'
                break
        gaps.append(dict(tick=start[1],until=cause,host_ms=end[0]-start[0],
                         guest_ticks=end[1]-start[1],host_video=end[6]-start[6],
                         host_music=end[7]-start[7],video=end[8]-start[8],music=end[9]-start[9]))
    return dict(taps=gaps, events=len(events), possibly_truncated=len(events)>=4096,
                focus=[[e[1],e[4]] for e in events if e[2]==19],
                counts={k:report['counts'].get(k,0) for k in (
                    'touch_up','video_data','video_ack_sent','music_data','lc_frames','lc_rejoin',
                    'lc_congestion_loss','lc_restart_adts','lc_unload','wave_nonzero','peer_goodbye_reply')},
                finished='final True True True True' in lines)


if __name__ == '__main__':
    print(json.dumps(review(Path(sys.argv[1]).read_text().splitlines()), indent=2))
