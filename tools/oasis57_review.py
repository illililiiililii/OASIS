"""Offline counters for controlled taps, censored at external interventions.
A post-tap DATA is not proof of causality. No claim from passive stillness.
"""
from ast import literal_eval
from pathlib import Path
import json
import sys


def video_balance(events):
    # Stream-level counts only. A successful send is not phone receipt.
    # CODEC and DATA both use paint_packet. STOP ends the credit window.
    streams, current, balance = [], None, {}
    for i, event in enumerate(events):
        kind, channel, code = event[2:5]
        if channel == 3:
            if kind == 1 and code == 0x8001:
                current = dict(start=event[1],codec=0,data=0,sent=0,failed=0,stop=None)
                streams.append(current)
            if current is not None:
                if kind == 1 and code in (0,1):
                    current['codec' if code else 'data'] += 1
                if kind in (2,3) and code == 0x8004:
                    current['sent' if kind==2 else 'failed'] += 1
                current['unmatched'] = current['codec']+current['data']-current['sent']
                if kind == 1 and code == 0x8002:
                    current['stop'] = event[1]
                    current = None
        if kind == 7 and code == 3:
            balance[i] = current['unmatched'] if current else None
    return streams, balance


def review(lines):
    report = literal_eval(next(row[13:] for row in reversed(lines) if row.startswith('AAP counters ')))
    events = literal_eval(next(row[11:] for row in lines if row.startswith('timeline50 ')))
    if not report['bound'] or report['headers'][1] or not events:
        raise ValueError('missing coverage')
    if any(a[1] > b[1] or a[6] > b[6] or a[7] > b[7] for a,b in zip(events, events[1:])):
        raise ValueError('discontinuous timeline')
    limits = [int(row.split()[-1]) for row in lines if row.startswith(
        ('rear ', 'clear ', 'operator nav ', 'operator radio ', 'operator end '))]
    streams, balance = video_balance(events)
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
        gaps.append(dict(tick=start[1],unmatched_at_up=balance[i],until=cause,host_ms=end[0]-start[0],
                         guest_ticks=end[1]-start[1],host_video=end[6]-start[6],
                         host_music=end[7]-start[7],video=end[8]-start[8],music=end[9]-start[9]))
    return dict(taps=gaps, streams=streams, events=len(events), possibly_truncated=len(events)>=4096,
                focus=[[e[1],e[4]] for e in events if e[2]==19],
                counts={k:report['counts'].get(k,0) for k in (
                    'touch_up','video_data','video_ack_sent','music_data','lc_frames','lc_rejoin',
                    'lc_congestion_loss','lc_restart_adts','lc_unload','wave_nonzero','peer_goodbye_reply')},
                finished='final True True True True' in lines)


def compare(sw, rear, missing):
    """Compare three audited, synthetic CE stream.json files. No personal media."""
    if sw['decoder']!='integer' or rear['decoder']!='dsp' or missing['decoder']!='dsp':
        raise ValueError('wrong role')
    if (not missing['drop_fence'] or rear['drop_fence'] or sw['drop_fence'] or
            sw['stream_sha256']!=rear['stream_sha256'] or
            not rear['independent_dsp'] or not missing['independent_dsp']):
        raise ValueError('unmatched inputs')
    result = {}
    for label,trial in zip(('sw','rear','missing'),(sw,rear,missing)):
        rows=trial['observations']
        pics=trial['pictures']
        if (not trial['verified'] or not trial['released'] or not trial['tls'] or
                trial['usb_sha256']!=sw['usb_sha256'] or trial['engine_sha256']!=sw['engine_sha256'] or
                not len(rows)==trial['acks']==trial['sent'] or not rows or
                not trial['irq26']==trial['received']==trial['acknowledged'] or
                sum(e[0]==0x803 for e in trial['transactions'])!=len(pics) or
                sum(x['fenced'] for x in pics)!=trial['retired'] or
                any(x['outside'] or x['missing'] for x in pics)):
            raise ValueError('incomplete trial '+label)
        mismatch=[row['ack'] for row in rows if row['rgb']!=row['reference']['rgb']]
        if label=='rear':
            trigger=trial['reverse']['events'][0]['sent']
            if mismatch != [trigger] or not trial['interrupted_scanout']:
                raise ValueError('unexplained display difference')
            if any(x['reference']!=y['reference'] for x,y in
                   zip(rows,sw['observations'],strict=True)):
                raise ValueError('different references')
        elif mismatch:
            raise ValueError('unexpected screen')
        if label=='missing' and [x['seq'] for x in pics if not x['fenced']]!=[trial['drop_fence']]:
            raise ValueError('quarantine')
        result[label]=dict(ack=trial['acks'],irq26=trial['irq26'],submissions=len(pics),
            returned=trial['retired'],non_aa_scanout=mismatch,
            min_available_at_ack=min(e['guest_available_bytes'] for e in rows))
    return result


if __name__ == '__main__':
    if len(sys.argv)==5 and sys.argv[1]=='--compare':
        output=compare(*(json.loads(Path(path).read_bytes()) for path in sys.argv[2:]))
    elif len(sys.argv)==2:
        output=review(Path(sys.argv[1]).read_text().splitlines())
    else:
        raise SystemExit("provide a motion log or --compare integer.json rear.json lost.json")
    print(json.dumps(output, indent=2))
