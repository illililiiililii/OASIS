"""Offline R14 review. Only read named local copies. Never issue an installation decision."""
import argparse
from collections import Counter
import json
import re
from pathlib import Path
import sys

from oasis61_field import _local, _read
from oasis86_bench import FILES, aac, sw_costs
from oasis86_visit import PHASE, _chain, inventory_snapshot, observations
from summarize_gd13my_field_log import summarize

EDITION = 'a011-r14-enhanced'
STEPS = (b'attach', b'version', b'tls', b'request', b'auth', b'resume', b'frame')
ENDS = (b'goodbye', b'release', b'cleanup', b'rejected', b'version-failed', b'stopped')
ERRORS = (OSError, ValueError, LookupError, TypeError, RuntimeError, AssertionError,
          ArithmeticError, StopIteration)


def projection(data):
    """One ordered trace per attachment. Never print arbitrary log text."""
    counts = Counter()
    stage = None
    for line in data.splitlines():
        if line.startswith((b'R14 verified', b'phone92 claimed', b'navigation ready')):
            stage = None
            continue
        if line.startswith(b'R14 phone version reply'):
            event = b'version'
        elif line.startswith(b'AA90 '):
            event = line[5:].split(b' ', 1)[0]
        else:
            continue
        if event == b'attach':
            stage = 0
        elif event in ENDS:
            counts[event.decode()] += 1
            if event == b'goodbye' and stage == len(STEPS):
                counts['reply_after_frame'] += 1
            stage = None
            continue
        if stage is not None and stage < len(STEPS) and event == STEPS[stage]:
            stage += 1
            counts[event.decode()] += 1
    return dict(ordered_counts=dict(counts), first_frame_sessions=counts['frame'],
                receiver_fps=None, touch=None, audible_output=None,
                normal_usb_return=None, evidence='operator_log_only')


def paired(folder, name):
    root = _local(folder)
    copies = [_local(root / p) / name for p in ('A', 'B')]
    if copies[0].samefile(copies[1]) or any(
            {item.name for item in p.parent.iterdir()} != {name} for p in copies):
        raise ValueError('distinct log-only copies required')
    raw = _read(copies[0])
    if any(_read(p) != raw for p in copies[::-1]):
        raise ValueError('inconsistent reads')
    return raw


def benchmark(folder, name):
    raw = paired(folder, FILES[name])
    if name == 'AAC':
        result = aac(raw)
        return dict(hz=result['hz'], RAW=result['RAW'], ADTS=result['ADTS'],
                    start_free=result['free_at_start'])
    result = sw_costs(raw)
    out = {'hz': result['header']['hz']}
    for session in result['sessions']:
        row = session['summary']
        out[session['codec']] = dict(decode_fps=row['decode_mfps']/1000,
            conversion_and_decode_ms=session['decode_plus_conversion_ms'],
            free_min=row['free_min'], heap_peak_sample=row['heap_peak_sample'])
    return out


def performance(raw):
    summary = summarize(raw)
    fields = ('complete_samples', 'elapsed_guest_ms', 'frames_presented', 'fps',
              'decode_ms_per_call', 'system_cpu_busy_percent', 'min_available_physical_bytes',
              'min_available_virtual_bytes', 'incomplete_samples', 'malformed_lines',
              'guest_tick_decreases', 'render_dropped', 'render_suppressed')
    out = {k: summary[k] for k in fields}
    if (not out['elapsed_guest_ms'] or out['incomplete_samples'] or
            out['malformed_lines'] or out['guest_tick_decreases']):
        raise ValueError('incomplete or mixed sample')
    return out


def snapshot(folder, phase):
    item, raw = inventory_snapshot(folder, phase, edition=EDITION)
    if raw is not None:
        item['registry_hints'] = hardware(raw)
    return item, raw


def hardware(raw):
    """No free-form registry strings. QPC is not the CPU clock."""
    cpu = (rb'REG Hardware\Description\System\CentralProcessor\0 ', rb'REG System\Platform ')
    hints, clocks = set(), set()
    for line in raw.splitlines():
        if not line.startswith(cpu):
            continue
        for key, _, value in (field.partition(b'=') for field in line.split()):
            if key in (b'~MHz', b'%007eMHz', b'%007EMHz') and re.fullmatch(rb'[1-9][0-9]{0,3}', value):
                clocks.add(int(value))
            if key in (b'ProcessorNameString', b'CPUName', b'CPUType', b'PlatformName', b'Identifier'):
                clean = value.replace(b'%0020', b' ').upper()
                for label in re.findall(rb'\b(?:OMAP[ -]?[0-9]{4}|DM[0-9]{3,4}|AM[0-9]{4}|CORTEX-A[0-9]{1,2})\b', clean):
                    hints.add(label.decode())
    return dict(cpu_labels=sorted(hints), reported_mhz=sorted(clocks),
                exact_soc_confirmed=False, measured_clock=False)


def restored_space(data):
    stages = ('install-pre', 'return-post')
    if not all('verified' in data.get(k, {}) for k in stages):
        return None
    a, b = [data[k]['gate']['volumes']['DiskA'] for k in stages]
    if (not all(type(v.get(f)) is int and v[f] >= 0 for v in (a,b)
                for f in ('total','block','available','free'))
            or any(a[f] != b[f] or not a[f] for f in ('total','block'))
            or not all(v['available'] <= v['free'] <= v['total'] for v in (a,b))):
        return None
    return {f: b[f]-a[f] for f in ('available','free')}


def review(folder):
    if not __debug__:
        raise RuntimeError('assertions required')
    root = _local(folder)
    names = {p.name for p in root.iterdir()}
    out = dict(edition=EDITION, installation='HOLD', physical_origin='unverified',
               soc=None, cpu_mhz=None, dsp=None, rb_placement=None, usb_mbps=None,
               inputs={}, issues=[], benchmark_kit_attested=False)
    issues, data = out['issues'], out['inputs']
    def collect(key, read):
        try:
            data[key] = read()
        except ERRORS:
            issues.append(key + ':invalid_or_different_copies')

    for phase in PHASE:
        if phase not in names:
            issues.append(phase + ':missing')
            continue
        collect(phase, lambda: snapshot(root/phase, phase)[0])
        if phase not in data:
            continue
        item = data[phase]
        issues.extend(phase + ':' + flag for flag in item.get('blockers', []))
        try:
            issues.extend(phase + ':' + flag for flag in observations(root/'sheets'/(phase+'.json'), phase))
        except ERRORS:
            issues.append(phase + ':worksheet_unconfirmed')
    out['restored_space_delta_bytes'] = restored_space(data)
    if any((out['restored_space_delta_bytes'] or {}).values()):
        issues.append('restored_space_changed')
    if all(k in data for k in PHASE):
        collect('chain', lambda: _chain(root, None, snapshot))
        issues.extend(data.get('chain', {}).get('blockers', []))

    pre = data.get('install-pre', {}).get('gate', {})
    for key in FILES:
        if key not in names:
            issues.append(key + ':missing')
            continue
        collect(key, lambda: benchmark(root/key, key))
        if key not in data:
            continue
        result = data[key]
        if result['hz'] != pre.get('timer', {}).get('qpc_hz'):
            issues.append(key + ':timer_unconfirmed')
        if key == 'AAC' and any(result[m]['over_frame_duration'] for m in ('RAW','ADTS')):
            issues.append('AAC:deadline_exceeded')
        peaks = [v['free_min'] for v in result.values() if isinstance(v, dict)]
        if max(*peaks, result.get('start_free', 0)) > pre.get('memory', {}).get('physical', 0):
            issues.append(key + ':ram_unconfirmed')
    for key, filename, parse in (('AA', 'status.log', projection), ('PERF', 'field.log', performance)):
        if key in names:
            collect(key, lambda: parse(paired(root/key, filename)))
    if 'AA' in data and not data['AA']['first_frame_sessions']:
        issues.append('AA:no_ordered_frame_evidence')
    issues.append('physical_checks_and_independent_recovery_required')
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    try:
        data = review(args.folder)
    except ERRORS:
        print('HOLD - invalid or incomplete local evidence')
        return 1
    print(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False))
    return 2  # Evidence only. No success code for an install workflow.


if __name__ == '__main__':
    sys.exit(main())
