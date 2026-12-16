"""Summarize .061 virtual-AA trials. Do not compare mismatched AUs."""
from argparse import ArgumentParser
from pathlib import Path
import json
import statistics


def summarize(folder):
    data = json.loads((folder/'aa.json').read_bytes())
    def require(value, reason):
        if not value:
            raise ValueError((folder, reason))

    mode = data.get('decoder', 'dsp')
    events = data['at_ack']
    timing = data['timing']
    require(data['tls'] and data['sent'] == data['acks'] == len(events) == len(timing) == 4, 'transport')
    require([r['rgb_matches_au'] for r in events] == [1,2,3,4], 'LCD mismatch')
    for index, (ref, event) in enumerate(zip(data['lcd_reference'], events, strict=True), 1):
        require(event['ack'] == index and event['rgb'] == ref['rgb'], 'wrong LCD digest')
        require(len(event['planes']) == 1 and event['planes'][0]['uyvy'] == ref['uyvy'], 'wrong UYVY digest')
    require(data['display_released'], 'no display release')
    require(data['acknowledged'] == data['received'] == len(data['firmware']), 'IRQ mismatch')
    require(data['dsp_version'] >= 2 and data['stop'] == 'guest_stopped', 'boot or stop')
    dsp = mode == 'dsp'
    require([r['decode_replies'] for r in events] == ([1,2,3,4] if dsp else [0]*4), 'decode order')
    if dsp:
        require(len(data['surfaces']) == 4, 'surface count')
        for i, (s, ack, t) in enumerate(zip(data['surfaces'], events, timing, strict=True)):
            require(s['submit'] <= s['reply'] <= s['irq_ack'] <= ack['ticks'], 'completion order')
            require(s['size'] == s['consumed'] == t['bytes'], 'AU size')
            require(ack['exact'] and s['packed'] if i else s['black'], 'pixels')
    rows = {}
    for line in (folder/'field-diagnostics.log').read_bytes().splitlines():
        cols = line.split()
        if len(cols) == 4 and all(cols[i].isdigit() for i in (0,2,3)):
            rows.setdefault(cols[1].decode('ascii'), []).append([int(v) for v in cols[2:]])
    def totals(name):
        return list(map(sum, zip(*rows[name])))
    cycles = folder/'cycles.json'
    sessions = json.loads(cycles.read_bytes()) if cycles.exists() else []
    count = len(sessions) if sessions else 1
    require(totals('ddraw_submit_ok') == [4*count,4*count], 'DirectDraw submission')
    require(totals('display_dropped_suppressed') == [0,0], 'dropped output')
    if dsp:
        require('dsp_fallback' not in rows and totals('vid_decode_try_ok') == [4*count,3*count], 'unexpected fallback')
        require(totals('vid_return_ok_unknown') == [count,0], 'driver cleanup was not confirmed')
    if sessions:
        require(2 <= count <= 20, 'invalid session count')
        require(len(rows['projection_cleanup']) == count, 'missing teardown')
        require(sum(tag == 0x803 for tag, _, _ in data['firmware']) == (4*count if dsp else 0), 'decode count')
        previous = 0
        for index, session in enumerate(sessions, 1):
            require(session['session'] == index and session['tls'] and
                    session['sent'] == session['acks'] == 4, 'session transport')
            require(len(session['pictures']) == (4 if dsp else 0), 'wrong cycle decode count')
            for k, (a, t, ref) in enumerate(zip(session['observations'], timing, data['lcd_reference'], strict=True)):
                require(a['ack'] == k+1 and a['decode_replies'] == (k+1 if dsp else 0)
                        and a['rgb'] == ref['rgb'] and len(a['planes']) == 1 and
                        a['planes'][0]['uyvy'] == ref['uyvy'] and previous < a['ticks'], 'cycle display')
                if dsp:
                    p = session['pictures'][k]
                    require(p['size'] == p['consumed'] == t['bytes'], 'stale AU')
                    require(previous < p['submit'] <= p['reply'] <= p['irq_ack'] <= a['ticks'], 'cycle order')
                    require(p['packed'] if k else p['black'], 'cycle output')
                previous = a['ticks']
        return dict(decoder=mode, sessions=count, frames=4*count, dsp_presented=3*count if dsp else 0,
                    software_presented=count if dsp else 4*count, irq_reads=data['received'],
                    driver_return_ok_unknown=totals('vid_return_ok_unknown'),
                    dropped_suppressed=totals('display_dropped_suppressed'),
                    last_decode_irq_ack_ticks=[x['pictures'][-1]['irq_ack'] for x in sessions if dsp],
                    guest_free_bytes_at_detach=[x.get('guest_available_bytes') for x in sessions],
                    usb=data['usb_sha256'], inputs=[t['h264_sha256'] for t in timing])
    free = [x[1] for x in rows['system_busy_ms_ram_free']]
    require(all(free), 'missing guest RAM sample')
    ms = [r['ack_ms'] for r in timing]
    guest = [1000*r['guest_ticks']/32768 for r in timing]
    report = dict(decoder=mode, inputs=[t['h264_sha256'] for t in timing],
                  usb=data['usb_sha256'], host_ack_ms=ms, guest_ack_ms=guest,
                  host_ack_median_after_first=statistics.median(ms[1:]),
                  guest_ack_median_after_first=statistics.median(guest[1:]),
                  guest_decode_calls_and_ms=totals('decode_calls_ms'),
                  guest_min_free_bytes=min(free), guest_final_free_bytes=free[-1],
                  guest_busy_and_elapsed_ms=[totals('system_busy_ms_ram_free')[0], totals('perf_ms_frames')[0]],
                  guest_present_samples_and_ms=totals('presentation_samples_ms'),
                  guest_dropped_suppressed=totals('display_dropped_suppressed'),
                  access_unit_bytes=[t['bytes'] for t in timing],
                  matched_lcd=[e['rgb_matches_au'] for e in events],
                  irq_reads_and_acks=[data['received'],data['acknowledged']],
                  driver_payload=[{k:s[k] for k in ('size','consumed','packed','black','irq_ack')}
                                  for s in data['surfaces']],
                  guest_ddraw_copy_send_ms=totals('ddraw_copy_send_ms'),
                  output_plane=[p['planes'][0]['vid'] for p in events],
                  driver_return_ok_unknown=totals('vid_return_ok_unknown'),
                  dsp_model_cycles=[cycles for op,cycles,_ in data['firmware'] if op == 0x803])
    if (folder/'aa-safety.json').exists():
        safety = json.loads((folder/'aa-safety.json').read_bytes())
        require(safety['state'] == 'complete', 'incomplete safety exercise')
        ticks = {e['event']: e['ticks'] for e in safety['events']}
        report.update(reverse_to_focus_loss_ms=1000*(ticks['focus-yielded']-ticks['reverse-requested'])/32768,
                      return_to_projection_ms=1000*(ticks['projection-restored']-ticks['reverse-cleared'])/32768,
                      queued_tap_to_ack_lcd_ms=1000*(ticks['last-frame']-ticks['tap-queued'])/32768)
    if 'host_cpu' in events[0]:
        elapsed = events[-1]['host_wall']-events[0]['host_wall']
        report.update(host_cpu_seconds=events[-1]['host_cpu']-events[0]['host_cpu'],
                      host_seconds=elapsed, observed_ack_per_second=3/elapsed,
                      host_max_sampled_rss=max(e['host_rss'] for e in events))
    return report


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('folders', type=Path, nargs='+')
    reports = [summarize(folder) for folder in parser.parse_args().folders]
    if any(r['inputs'] != reports[0]['inputs'] for r in reports):
        raise ValueError('unequal input streams')
    print(json.dumps(reports, indent=2))
