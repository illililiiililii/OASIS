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
    require(totals('ddraw_submit_ok') == [4,4], 'DirectDraw submission')
    require(totals('display_dropped_suppressed') == [0,0], 'dropped output')
    if dsp:
        require('dsp_fallback' not in rows and totals('vid_decode_try_ok') == [4,3], 'unexpected fallback')
    ms = [r['ack_ms'] for r in timing]
    guest = [1000*r['guest_ticks']/32768 for r in timing]
    report = dict(decoder=mode, inputs=[t['h264_sha256'] for t in timing],
                  usb=data['usb_sha256'], host_ack_ms=ms, guest_ack_ms=guest,
                  host_ack_median_after_first=statistics.median(ms[1:]),
                  guest_ack_median_after_first=statistics.median(guest[1:]),
                  guest_decode_calls_and_ms=totals('decode_calls_ms'),
                  guest_min_free_bytes=min(x[1] for x in rows['system_busy_ms_ram_free']),
                  guest_ddraw_copy_send_ms=totals('ddraw_copy_send_ms'),
                  output_plane=[p['planes'][0]['vid'] for p in events],
                  driver_return_ok_unknown=totals('vid_return_ok_unknown'),
                  dsp_model_cycles=[cycles for op,cycles,_ in data['firmware'] if op == 0x803])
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
