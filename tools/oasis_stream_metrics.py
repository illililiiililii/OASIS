"""Aggregate verified stream23 runs. Exclude first ACK from steady-state rates."""
import argparse
import json
from pathlib import Path
from statistics import median


def guest(folder):
    d = json.loads((folder/'stream.json').read_bytes())
    n, rows = d['acks'], d['observations']
    if (not d['verified'] or d['drop_fence'] or 'reverse' in d or n < 2 or
            n != len(rows) or n != len(d['timing']) or not d['released']):
        raise ValueError('require clean verified playback')
    fields = {}
    for line in (folder/'field-diagnostics.log').read_bytes().splitlines():
        cols = line.split()
        if len(cols) == 4 and all(cols[i].isdigit() for i in (0,2,3)):
            fields.setdefault(cols[1].decode('ascii'), []).append(tuple(map(int,cols[2:])))

    def total(name):
        return list(map(sum, zip(*fields[name])))

    if total('ddraw_submit_ok') != [n,n] or total('display_dropped_suppressed') != [0,0]:
        raise ValueError('failed presentation')
    if d['decoder'] == 'dsp' and ('dsp_fallback' in fields or
            total('vid_return_ok_unknown') != [1,0] or d['retired'] != len(d['pictures'])):
        raise ValueError('DSP fallback or uncertain release')
    wall = d['host_between_acks']
    times = d['timing']
    dsp = [p['host_dsp_ns']/1e6 for p in d['pictures'] if p['au'] > 1]
    return dict(decoder=d['decoder'], frames=n, lcd_distinct=len({r['rgb'] for r in rows}),
                host_fps=(n-1)/wall['wall_seconds'],
                host_core_equivalents=wall['process_cpu_seconds']/wall['wall_seconds'],
                host_peak_rss=wall['peak_sampled_rss_bytes'],
                host_first_ack_ms=times[0]['ack_ms'],
                host_ack_median_ms=median(t['ack_ms'] for t in times[1:]),
                guest_ack_median_ms=median(t['guest_ticks']*1000/32768 for t in times[1:]),
                host_dsp_median_ms=median(dsp) if dsp else None,
                guest_min_free=min(r['guest_available_bytes'] for r in rows),
                guest_decode_calls_ms=total('decode_calls_ms'),
                guest_ddraw_copy_send_ms=total('ddraw_copy_send_ms'),
                guest_dropped_suppressed=total('display_dropped_suppressed'),
                retired=d['retired'], usb=d['usb_sha256'], engine=d['engine_sha256'],
                stream=d['stream_sha256'], inputs=[t['h264_sha256'] for t in times])


def live(folder):
    rows = [json.loads(line) for line in (folder/'live.jsonl').read_bytes().splitlines()]
    frames = [r for r in rows if r['event']=='ack']
    end = rows[-1]
    if (len(frames) < 2 or end['event']!='end' or not end['released'] or end['retired']!=end['pictures']
            or end['received']!=end['acknowledged'] or end['verified']!=len(frames)
            or not all(r['lcd']['visible'] and r['lcd']['vid']==2 and r['fenced'] and
                       r['size']==r['consumed'] and not r['missing'] and
                       r['submit']<=r['reply']<=r['irq_ack']<=r['retired']<=r['ticks'] for r in frames)):
        raise ValueError('incomplete phone evidence')
    seq = previous = 0
    for index, frame in enumerate(frames, 1):
        seq += 1 + int(frame['retry'])
        if (frame['verified'] != index or frame['seq'] != seq or
                (index != 1 and frame['retry']) or previous > frame['submit'] or
                frame['packed_sha256'] != frame['lcd']['plane_sha256'] or
                (frame['retry'] and frame['black'] and not frame.get('normal_black_retry'))):
            raise ValueError('invalid phone sequence or scanout')
        previous = frame['ticks']
    if seq != end['retired']:
        raise ValueError('trailing unacknowledged output')
    span = frames[-1]['t']-frames[0]['t']
    if span <= 0:
        raise ValueError('invalid observation window')
    elapsed = [r['host_dsp_ns']/1e6 for r in frames[1:] if 'host_dsp_ns' in r]
    data = dict(stop=end['reason'], frames=len(frames), retired=end['retired'],
                verified_seconds=span, host_fps=(len(frames)-1)/span,
                lcd_distinct=len({r['lcd']['lcd_rgb'] for r in frames}),
                startup_retry=frames[0]['retry'], touches=sum(r['event']=='touch' for r in rows),
                host_core_equivalents=(frames[-1]['cpu']-frames[0]['cpu'])/span,
                host_peak_rss=max(r['rss'] for r in frames),
                guest_free_change=frames[-1]['guest_available_bytes']-frames[0]['guest_available_bytes'],
                guest_min_free=min(r['guest_available_bytes'] for r in frames),
                median_interval_ms=median(r['interval_ms'] for r in frames[1:]),
                max_interval_ms=max(r['interval_ms'] for r in frames[1:]),
                irq_acknowledged=end['acknowledged'], display_released=end['released'],
                input_bytes=sum(r['size'] for r in frames))
    if len(elapsed) == len(frames)-1:
        data.update(host_dsp_median_ms=median(elapsed),
                    host_dsp_fraction=sum(elapsed)/(span*1000))
    return data


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folders', type=Path, nargs='+')
    p.add_argument('--phone', action='store_true')
    args = p.parse_args()
    results = [(live if args.phone else guest)(folder) for folder in args.folders]
    if not args.phone:
        for name in ('usb','engine','stream','inputs'):
            if any(row[name]!=results[0][name] for row in results):
                raise ValueError('mismatched '+name)
        for row in results:
            del row['inputs']
    print(json.dumps(results, indent=2))
