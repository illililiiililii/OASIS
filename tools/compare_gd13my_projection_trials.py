"""Pair virtual-phone frames by session, position and stream digest, not by wall clock."""
import argparse
import json
from pathlib import Path
from statistics import median


def compare(before, after):
    trials = [json.loads(path.read_bytes()) for path in (before, after)]
    baseline, candidate = (t['cycles'] for t in trials)
    if not baseline or len(baseline) != len(candidate):
        raise ValueError('Session counts differ or are empty')
    for name in ('boot_clock_mhz', 'usb_clock_mhz', 'nominal_fps'):
        if trials[0][name] != trials[1][name]:
            raise ValueError('Different ' + name)
    matches = []
    for old, new in zip(baseline, candidate):
        for cycle in old, new:
            if not cycle['frames_sent'] == cycle['frames_acked'] == len(cycle['frame_timing']):
                raise ValueError('Incomplete video accounting')
        for a, b in zip(old['frame_timing'], new['frame_timing']):
            if not a['h264_sha256'] or a['h264_sha256'] != b['h264_sha256']:
                raise ValueError('Mismatched input at pair ' + str(len(matches)))
            matches.append((a, b))
    if not matches:
        raise ValueError('No matched frames')
    result = {'paired': len(matches)}
    for index, (label, cycles) in enumerate((('before', baseline), ('after', candidate))):
        def total(key):
            return sum(c[key] for c in cycles)
        result[label] = {
            'all_acks': total('frames_acked'),
            'all_acks_per_guest_second': total('frames_acked') / total('stream_guest_seconds'),
            'all_stream_host_cpu_seconds_per_wall_second':
                total('stream_host_cpu_seconds') / total('stream_wall_seconds'),
            'paired_guest_ack_median_ms': median(p[index]['guest_ticks'] for p in matches) * 1000 / 32768,
            'paired_host_ack_median_ms': median(p[index]['ack_ms'] for p in matches),
            'initial_focus_guest_median_ms': median(c['startup_audio_focus']['guest_ms'] for c in cycles),
        }
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before', type=Path)
    parser.add_argument('after', type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.before, args.after), indent=2))
