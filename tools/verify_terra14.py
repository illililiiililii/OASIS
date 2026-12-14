"""Audit committed .061 CE measurements without checkout, guest or USB access."""
import csv
from hashlib import sha256
import io
import json
from math import ceil, isclose
from pathlib import Path
from statistics import mean, median
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]
REV = '962483e34cdae07a053271c3c8437e4f1c90c52b'
LOGS = 'docs/research/aa-pipeline-profiling/RAW_LOGS'
INPUT = 'e1909d829a33b68c341cba4cf6e5c888bcd65ac36af46bf21f53c25703abaf4d'
ROUTES = {'planar': ('-planar', 68), 'packed': ('u', 68), 'h264bsd': ('h', 68),
          'software': ('gdi', 83), 'dsp': ('dspfix', 88)}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def load_logs():
    raw = subprocess.check_output(['git', 'archive', '--format=tar', REV, LOGS + '/terra14*'], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(raw)) as files:
        return {Path(m.name).name[7:]: files.extractfile(m).read().decode('utf-8-sig')
                for m in files if m.isfile()}


def lines(raw):
    return [(int(t), name, int(x), int(y)) for t, name, x, y in
            (line.split() for line in raw.splitlines())]


def timing(packets):
    check([p['index'] for p in packets] == list(range(36)), 'Wrong packet indices')
    check(sha256(b''.join(bytes.fromhex(p['sha256']) for p in packets)).hexdigest() == INPUT,
          'Packet content differs from Astra 609b07f')
    host = [p['host_ack_ms'] for p in packets]
    guest = [p['guest_ticks']*1000/32768 for p in packets]
    check(min(host) > 0 and min(guest) > 0, 'Invalid ACK duration')
    return dict(n=len(host), host_mean_ms=mean(host), guest_mean_ms=mean(guest),
                host_median_ms=median(host), host_p95_ms=sorted(host)[ceil(.95*len(host))-1],
                host_max_ms=max(host))


def stages(log, dsp):
    records = {}
    count = 0
    end = None
    for _, name, key, value in log:
        if not name.startswith('trace_'):
            continue
        check(end is None, 'Trace after completion')
        if name == 'trace_dropped':
            end = (key, value)
            continue
        row = records.setdefault(key, {})
        check(name not in row and 0 <= value < 2**32, 'Duplicate event or invalid timestamp')
        row[name] = value
        count += 1
    check(end == (0, count) and len(records) >= 40, 'Missing or dropped trace')
    check(sorted(records) == list(range(1, len(records)+1)), 'Non-contiguous message IDs')
    previous = None
    gaps = []
    for key in sorted(records):
        row = records[key]
        order = ['assembly_begin', 'assembly_end']
        if key > 3:
            order += ['push_begin']
            if key == 4 and dsp:
                order += ['dsp_init_begin', 'dsp_init_end', 'fallback_begin', 'fallback_end']
            order += ['push_end', 'ack_begin', 'ack_end']
        names = {'trace_'+label for label in order}
        if not dsp and key > 3:
            names.update(('trace_decode_cost', 'trace_copy_cost', 'trace_send_cost'))
        check(set(row) == names, 'Incomplete trace or unexpected operation')
        seq = [row['trace_'+label] for label in order]
        check(all((b-a) % 2**32 < 2**31 for a, b in zip(seq, seq[1:])), 'Inverted event order')
        if key > 3:
            if previous is not None:
                gaps.append((seq[0]-previous) % 2**32)
            previous = seq[-1]
    check(max(gaps) < 2**31, 'Assembly overlapped prior ACK')
    summary = dict(messages=len(gaps)+1, min_gap=min(gaps), median_gap=median(gaps), max_gap=max(gaps))
    if dsp:
        for phase in ('dsp_init', 'fallback'):
            row = records[4]
            summary[phase] = (row['trace_'+phase+'_end']-row['trace_'+phase+'_begin']) % 2**32
    else:
        # Same guest clock domain. Never use the first column of buffered trace
        # events for latency. video_focus is emitted directly, without buffering.
        focus = [(t, x) for t, k, x, y in log if k == 'video_focus']
        check([x for _, x in focus] == [1, 2, 1], 'Unexpected focus transitions')
        left = records[39]['trace_ack_end']  # 3 control messages then 36 video packets
        right = records[40]['trace_assembly_begin']
        edges = (left, focus[1][0], focus[2][0], right)
        durations = [(b-a) % 2**32 for a, b in zip(edges, edges[1:])]
        check(sum(durations) == gaps[35] == max(gaps), 'Focus outside longest ACK gap')
        summary.update(ack36_to_focus_loss=durations[0], focus_loss_to_restore=durations[1],
                       restore_to_assembly37=durations[2], prefix35_median=median(gaps[:35]),
                       prefix35_mean=round(mean(gaps[:35]), 3), prefix35_max=max(gaps[:35]))
    return summary


def detail(log):
    events = [(key, x, y) for _, key, x, y in log if key.startswith('dsp_')]
    expected = [('dsp_detail_'+name+'_ms_ok', outcome) for name, outcome in
                [('claim', 1), ('open', 1), ('input', 1), ('output', 1), ('init', 0)]]
    check([(k, y) for k, x, y in events[:-1]] == expected and events[-1] == ('dsp_fallback', 5, 1),
          'Unexpected DSP outcome')
    return events[-2][1]


def verify_run(data, row, table):
    summary = row.get('summary', row)
    run = row.get('name') or row['run']
    mode = summary['mode']
    prefix, code = ROUTES[mode]
    i = 1 if run == 'terra2' else int(run[-1])
    check(i in (1, 2, 3) and run == ('terra2' if mode == 'planar' and i == 1 else
          'terra14'+('p' if mode == 'planar' else prefix)+str(i)), 'Unrecognized run')
    base = prefix + str(i)
    log = lines(data[base+'-field.log'])
    check([(x, y) for _, k, x, y in log if k == 'video_mode'] == [(code, 0)], 'Wrong route')
    totals = row['field_totals']
    windows = [t for t, k, _, _ in log if k == 'perf_ms_frames']
    check(windows and len(windows) == len(set(windows)), 'Invalid measurement windows')
    for label, expected in totals.items():
        field, col = label.rsplit('_', 1)
        entries = [e for e in log if e[1] == field]
        check([e[0] for e in entries] == windows, 'Missing or duplicated interval '+field)
        check(sum(e[2 if col == 'a' else 3] for e in entries) == expected, 'Field mismatch '+label)
    ack = summary.get('inputs') or row['acked']
    shown = totals['perf_ms_frames_b']
    dropped = totals['display_dropped_suppressed_a']
    check(shown+dropped == ack, 'Packets not accounted for')
    check((totals['vid_init_try_ok_a'], totals['vid_init_try_ok_b'],
           totals['vid_decode_try_ok_a'], totals['vid_decode_try_ok_b']) ==
          (int(mode == 'dsp'), 0, 0, 0), 'Unexpected VID operation')
    metrics = timing(row['packets'])
    metrics.update(guest_rendered_total=shown, guest_dropped_total=dropped, ack_total=ack,
                   guest_free_bytes=min(y for _, k, x, y in log if k == 'system_busy_ms_ram_free'),
                   host_cpu_s=summary['stream_host_cpu_s'], host_stream_s=summary['stream_host_s'])
    check(table['run'] == run and table['mode'] == mode, 'CSV identity mismatch')
    for label, expected in metrics.items():
        check(isclose(float(table[label]), expected, rel_tol=1e-10), 'CSV mismatch '+label)
    on = row['rear'][0]
    trace = list(map(json.loads, data[base+'-rear.jsonl'].splitlines()))
    start, = [r for r in trace if r['event'] == 'on']
    lcd = [r for r in trace if r['event'] == 'lcd']
    check(start['rate'] == 16000000 and trace[0]['pixels'] == 'P6' and
          [r['number'] for r in lcd] == on['numbers'] and on['two_new_samples'] and
          len(set(on['numbers'])) == 2 and start['frames'] < lcd[0]['frames'] < lcd[1]['frames'],
          'Bad rear marker evidence')
    extra = {}
    if mode == 'dsp':
        trace = stages(log, True)
        check(trace['messages'] == ack, 'DSP trace count')
        extra = dict(init_ms=trace['dsp_init'], fallback_ms=trace['fallback'])
    return dict(run=run, mode=mode, ack_ms=round(metrics['host_mean_ms'], 3),
                guest_ms=round(metrics['guest_mean_ms'], 3), first_rear_host_ms=round(
                    (lcd[0]['t']-start['t'])*1000, 2), rendered=shown, dropped=dropped,
                gdi_ms_per_render=round(totals['bgra_gdi_ms_b']/shown, 2), **extra)


def audit(data):
    rows = [row for file in ('-nine-v2', '-gdi123', '-dsp123')
            for row in json.loads(data[file+'.json'])['runs']]
    tables = list(csv.DictReader(data['-all-modes-v2.csv'].splitlines()))
    verified = [verify_run(data, row, table) for row, table in zip(rows, tables, strict=True)]
    check(len({r['run'] for r in verified}) == len(verified) == 15, 'Missing or duplicate run')
    traces = [stages(lines(data['trace'+str(i)+'-field.log']), False) for i in (1, 2, 3)]
    extra = lines(data['dspdetail1-field.log'])
    check(all((x, y) == (0, 0) for _, key, x, y in extra if key == 'vid_decode_try_ok')
          and any(k == 'vid_decode_try_ok' for _, k, _, _ in extra), 'Unverified DSP submission')
    return dict(revision=REV, input_sha256=INPUT, runs=verified, trace_guest_ms=traces,
                dsp_detail_guest_ms=dict(**stages(extra, True), init_ioctl=detail(extra)))


if __name__ == '__main__':
    print(json.dumps(audit(load_logs()), indent=2))
