"""Offline R14 through R17 review. Only read named local copies. Never issue an installation decision."""
import argparse
import csv
from collections import Counter
import json
import re
from pathlib import Path
import sys

from oasis61_field import _local, _read, LOG
from oasis86_bench import FILES, aac, sw_costs
from oasis86_visit import PHASE, _chain, inventory_snapshot, observations
from summarize_gd13my_field_log import summarize, SAMPLE_EVENTS
from gd13my_field_accel_log import summarize as accelerate
from oasis92_timing import timing

EDITION = 'a011-r14-enhanced'
SIDE = ('a011-r15-enhanced','a011-r16-enhanced','a011-r17-enhanced')
USB_EVENTS = ('usb_accessory_open', 'usb_accessory_end', 'usb_gate_cancelled', 'usb_deadline',
              'usb_submit_failed', 'usb_status_unavailable', 'usb_transfer_status',
              'usb_invalid_length', 'usb_projection_interrupted', 'usb_transfer_close_failed',
              'usb_pipe_close_failed', 'usb_pipe_open_failed')
STEPS = (b'attach', b'version', b'tls', b'request', b'auth', b'resume', b'frame')
# Closed event names from oasis90_fast.EVENTS and EXIT92. Never echo model,
# session or device labels supplied in the log. EXIT92 is PC-only, and a
# successful goodbye reply still cannot attest a normal USB role change.
EXITS = tuple(b'end-' + bytes([code]) for code in b'123456789ABCD')
INTERRUPTS = (b'rejected', b'version-failed', b'read', b'incomplete', b'receive', b'output')
ENDS = (b'goodbye', b'release', b'cleanup', b'stopped') + INTERRUPTS + EXITS
BOUNDARIES = (b'R14 verified', b'R15 verified', b'R16 verified', b'R17 verified', b'phone92 claimed', b'phone92 parked',
              b'phone92 unavailable', b'navigation ready', b'AA90 ready ')
ERRORS = (csv.Error, OSError, ValueError, LookupError, TypeError, RuntimeError, AssertionError,
          ArithmeticError, StopIteration)


def projection(data):
    """One ordered trace per attachment. Never print arbitrary log text."""
    counts = Counter()
    stage = None
    for line in data.splitlines():
        if line.startswith(BOUNDARIES):
            stage = None
            continue
        if line in (b'R14 phone version reply',b'R17 phone version reply'):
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
        # Stock display can preempt a resumed route before its first frame.
        # Require the new resume while keeping earlier authentication evidence.
        if event == b'yield' and stage == len(STEPS)-1:
            stage -= 1
        if stage is not None and stage < len(STEPS) and event == STEPS[stage]:
            stage += 1
            counts[event.decode()] += 1
    faults = {key.decode(): counts[key.decode()] for key in INTERRUPTS + EXITS
              if key not in (b'end-2', b'end-C') and counts[key.decode()]}
    return dict(ordered_counts=dict(counts), first_frame_sessions=counts['frame'],
                wait_sequences=counts['attach'], sequences_without_frame=counts['attach']-counts['frame'],
                fault_markers=faults, phone_attempts=None,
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
    # A five-line batch is emitted with one tick. Reject a splice across
    # two captures even if the event names happen to be in the right order.
    if any(summary['events'].get(k, 0) > 1 for k in ('video_mode','projection_cleanup','usb_accessory_open')):
        raise ValueError('separate session logs required')
    rows = [line.decode('ascii').split() for line in raw.splitlines()]
    ticks, ram, va = [], [], []
    longest = run = 0
    for i, (t, name, a, b) in enumerate(rows):
        if name != 'perf_ms_frames':
            continue
        group = rows[i:i+5]
        if (tuple(x[1] for x in group) != SAMPLE_EVENTS or any(x[0] != t for x in group)
                or not int(a) or int(group[3][3]) > int(group[4][2])):
            raise ValueError('mixed ticks, invalid time or RAM')
        if ticks and int(t) <= ticks[-1]:
            raise ValueError('repeated window')
        run = (run if ticks and int(t)-ticks[-1] == int(a) else 0) + int(a) if int(b)==0 else 0
        longest = max(longest,run)
        ticks.append(int(t))
        ram.append(int(group[3][3]))
        va.append(int(group[4][3]))
    if len(ticks) != out['complete_samples']:
        raise ValueError('unmatched window')
    for name in SAMPLE_EVENTS:
        if summary['events'][name] != len(ticks):
            raise ValueError('duplicate or orphan field')
    detail = accelerate(raw)
    out.update(zero_picture_window_ms=longest, exact_max_frame_gap_ms=None,
               ram_free_change=ram[-1]-ram[0], va_free_change=va[-1]-va[0],
               pcm=detail['audio'], stages=detail['guest_stage_totals'],
               usb_events={k:summary['events'][k] for k in USB_EVENTS if k in summary['events']},
               observed_rx_mbps=None, speaker_verified=False, display_scanout_verified=False)
    stages = out['stages']
    if isinstance(stages,dict) and stages['windows']==len(ticks):
        out['observed_rx_mbps'] = round(stages['rx_calls_bytes'][1]*8/(stages['elapsed_ms']*1000),4)
    return out


def snapshot(folder, phase, *, edition=EDITION):
    # A STOP in either independent read must not disappear behind a
    # mismatched pair, even when one read otherwise looks complete.
    if edition in SIDE and phase in PHASE:
        from gates48_review import review as gate_review
        stop = {}
        for copy in ('A','B'):
            try:
                blob = _read(_local(folder/copy)/LOG)
                if blob.startswith(b'OASIS43 gate0_probe NEW\r\n') and b'FAIL install.a_' in blob:
                    rec = gate_review(blob)
                    if rec['status'] == 'STOP':
                        stop[copy] = rec['marker']
            except ERRORS:
                continue  # normal checks below still reject any invalid input
        if stop:
            issues = ['install_marker_present_or_unknown']
            try:
                evidence = gate_review(paired(folder, LOG))
                if evidence['status'] != 'STOP' or stop != dict.fromkeys(('A','B'),evidence['marker']):
                    raise ValueError('unstable marker evidence')
            except ERRORS:
                issues.append('invalid_or_different_copies')
            return dict(phase=phase,installation='HOLD',decision='STOP',marker_stop=stop,
                        blockers=issues), None
    item, raw = inventory_snapshot(folder, phase, edition=edition)
    if raw is not None:
        item['registry_hints'] = hardware(raw)
        if edition in SIDE and 'verified' not in item:
            from oasis92_inventory import interruption
            try:
                if paired(folder,LOG) != raw:
                    raise ValueError('unpaired interrupted inventory')
                item['interruption'] = interruption(raw,edition=edition)
                if item['interruption']['manager_backup_body'] != 'absent':
                    item['blockers'].append('manager_backup_entry_present')
            except ERRORS:
                item['blockers'].append('cannot_establish_interrupted_state')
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


def r15_space(data, *, version='r15'):
    """Negative screening only, not a physical allocation or deletion guarantee.

    The virtual menu cycle allocated 322419 -> 319746 clusters. See the two
    conservative restore peaks in oasis93/contract.json. One extra directory
    cluster or an unrecognized geometry must remain visible to the operator.
    """
    if version not in ('r15','r16','r17'):
        raise ValueError('unrecognized layout')
    # R16/R17 panel grows by three 512-byte clusters. Same manager and side resource.
    installed = 319749 if version in ('r16','r17') else 319746
    out = {'release_confirmed': None, 'physical_layout_known': False,
           'safe_to_retry': False, 'issues': [], 'steps': {}}
    free = {}
    for phase in PHASE:
        item = data.get(phase, {})
        if not item.get('verified'):
            continue
        block = item['gate']['volumes']['DiskA']
        if (block.get('block') != 512 or block.get('total') != 262144000
                or not all(type(block.get(k)) is int and block[k] % 512 == 0 for k in ('free','available'))
                or not 0 <= block['available'] <= block['free'] <= block['total']):
            out['issues'].append(phase+':unknown_r15_geometry')
            continue
        free[phase] = block['free']
        if phase not in ('install-pre','return-pre'):
            continue
        install = phase == 'install-pre'
        occupied = 322419 if install else installed
        peak = 323427 if install else 323402
        usable = min(block['available'], block['free'])
        step = out['steps'][phase] = {
            'available': usable, 'floor_bytes': 65536*512,
            'model_delta_bytes': (peak-occupied)*512,
            'after_floor_bytes': usable-(65536+peak-occupied)*512,
        }
        if step['after_floor_bytes'] < 0:
            out['issues'].append(phase+':below_r15_model_reserve')
        if not install:
            # Model just the seventh missing deletion. Other failures could
            # cost more. Even a positive value never permits a retry.
            step['side_not_released_bytes'] = usable-(65536+356900-occupied)*512
            if step['side_not_released_bytes'] < 0:
                out['issues'].append(phase+':r15_side_release_space_risk')
    expected = (322419-installed)*512
    for prefix, change in (('install',expected), ('return',-expected)):
        pre,post = prefix+'-pre',prefix+'-post'
        if pre in free and post in free:
            actual = free[post]-free[pre]
            out['steps'][pre].update(free_change=actual,model_change=change)
            if actual != change:
                out['issues'].append(prefix+':r15_space_delta_review')
    if version!='r15':
        out['issues']=[issue.replace('r15_',version+'_') for issue in out['issues']]
    return out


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


def review(folder, *, edition=EDITION):
    if edition not in (EDITION, *SIDE):
        raise ValueError('choose a fixed build')
    if not __debug__:
        raise RuntimeError('assertions required')
    root = _local(folder)
    names = {p.name for p in root.iterdir()}
    out = dict(edition=edition, installation='HOLD', physical_origin='unverified',
               soc=None, cpu_mhz=None, dsp=None, rb_placement=None, usb_mbps=None,
               inputs={}, issues=[], benchmark_kit_attested=False)
    issues, data = out['issues'], out['inputs']
    snapshots = {}

    def capture(phase):
        item, raw = snapshot(root / phase, phase, edition=edition)
        snapshots[phase] = item, raw
        return item

    def collect(key, read):
        try:
            data[key] = read()
        except ERRORS:
            issues.append(key + ':invalid_or_different_copies')

    for phase in PHASE:
        if phase not in names:
            issues.append(phase + ':missing')
            continue
        collect(phase, lambda: capture(phase))
        if phase not in data:
            continue
        item = data[phase]
        issues.extend(phase + ':' + flag for flag in item.get('blockers', []))
        try:
            issues.extend(phase + ':' + flag for flag in observations(root/'sheets'/(phase+'.json'), phase))
        except ERRORS:
            issues.append(phase + ':worksheet_unconfirmed')
    if edition in SIDE:
        version=edition.split('-')[1]
        model=out[version+'_space']=r15_space(data,version=version)
        issues.extend(model['issues'])
    out['restored_space_delta_bytes'] = restored_space(data)
    if any((out['restored_space_delta_bytes'] or {}).values()):
        issues.append('restored_space_changed')
    if all(k in data for k in PHASE):
        collect('chain', lambda: _chain(root, None, lambda path, stage: snapshots[stage]))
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
    if 'rear.csv' in names:
        collect('rear', lambda: timing(_read(root/'rear.csv')))
        if 'rear' in data:
            issues.extend('rear:' + code for code in data['rear']['flags'])
            issues.extend('rear:missing_' + key for key in data['rear']['missing'])
    else:
        issues.append('rear:no_manual_timing')
    if 'AA' in data:
        aa = data['AA']
        if not aa['first_frame_sessions']:
            issues.append('AA:no_ordered_frame_evidence')
        if aa['sequences_without_frame']:
            issues.append('AA:wait_without_frame')
        if aa['fault_markers']:
            issues.append('AA:interrupted_trace')
    issues.append('physical_checks_and_independent_recovery_required')
    return out


def brief(data):
    version = data['edition'].split('-')[1].upper()
    rows = [f'A011-{version} · 실기 설치 보류 · 로그 출처와 독립 복구 수단 별도 확인']
    signals = data['inputs']
    for phase, title in zip(PHASE, ('G1 순정', 'G2 설치 후', 'G3 복원 전', 'G4 복원 후')):
        current = signals.get(phase, {})
        verified = current.get('verified', {}).get('files')
        label = f'APP {verified}개 대조' if verified else '파일 확인 불가'
        rows.append(f'{title}   {label}')
        if 'marker_stop' in current:
            labels = {'present':'있음','unknown':'판독 불가'}
            status = ' · '.join(k+' '+labels[v] for k,v in current['marker_stop'].items())
            rows.append(f"  즉시 중단 · 설치 표식 {status} · 삭제·재실행 금지")
        if 'interruption' in current:
            h = current['interruption']
            rows.append(f"  관리자 본문 {h['manager']} · RBMedia {h['rb']} · 별도 리소스 {h['side']}"
                        f" · 추가 파일 {h['additions']}/7 · 자동 재시도 금지")
            if h['manager_backup_body'] != 'absent':
                rows.append(f"  관리자 .up 잔존 {h['manager_backup_body']} · 독립 복구 미확인 · 변경 금지")
    for phase,step in data.get(version.lower()+'_space',{}).get('steps',{}).items():
        label = '설치' if phase=='install-pre' else '복원'
        rows.append(f"{label} 공간 모형 · 32MiB 보존 후 {step['after_floor_bytes']:+,} 바이트")
        if 'side_not_released_bytes' in step:
            rows.append(f"  7번째 파일 선삭제 실패 시 {step['side_not_released_bytes']:+,} 바이트 · 삭제 여부 미확인")
        if 'free_change' in step:
            rows.append(f"  여유 변화 {step['free_change']:+,} · 가상 기준 {step['model_change']:+,} 바이트")
    delta = data.get('restored_space_delta_bytes')
    if delta is not None:
        rows.append(f"복원 후 DiskA 여유 변화 {delta['free']:+,} 바이트 · 배치 별도 확인")
    if 'SW' in signals:
        for codec in ('H264BSD','FFMPEG'):
            rows.append(f"{codec}   독립 복호 {signals['SW'][codec]['decode_fps']} fps")
    if 'AAC' in signals:
        for key in ('RAW', 'ADTS'):
            rows.append(f"AAC {key}   기한 초과 {signals['AAC'][key]['over_frame_duration']}/96")
    if 'AA' in signals:
        aa = signals['AA']
        rows.append(f"AA   대기 {aa['wait_sequences']}회 · 첫 영상 기록 {aa['first_frame_sessions']}회"
                    f" · 영상 뒤 종료 응답 {aa['ordered_counts'].get('reply_after_frame',0)}회"
                    " · 연결 시도 횟수·지속 재생·USB 복귀 미판정")
        if aa['fault_markers']:
            rows.append('  중단 표식  ' + ' · '.join(
                f'{name} {count}건' for name,count in aa['fault_markers'].items()))
    if 'PERF' in signals:
        p = signals['PERF']
        rows.append(f"표시 {p['fps']} fps · 연속 무표시 표본 {p['zero_picture_window_ms']} ms")
    for row in signals.get('rear', {}).get('records', ()):
        rows.append(f"{row['state']} {row['context']} #{row['trial']}   첫 영상 {row['first_ms']:.1f} ms"
                    f" · 경고 {row['warning_ms']:.1f} · 선 {row['guides_ms']:.1f} · 전체 합성 {row['complete_ms']:.1f} ms"
                    f" · 복귀 {row['release_ms']:.1f} · 터치 {row['touch_recovered_ms']:.1f} ms"
                    f" · 검정/부분 {row['black']}/{row['partial']} · 경고음 {row['sound']}")
        if 'full_delta_ms' in row:
            rows.append('  순정 대비(ms) ' + ' · '.join(
                f"{title} {row[name+'_delta_ms']:+.1f}" for title, name in zip(
                    ('최초','경고','선','완성','복귀','터치'),
                    ('first','warning','guides','full','release','touch'))))
    return '\n'.join([*rows, '중단 또는 확인할 항목', *dict.fromkeys(data['issues'])])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--brief', action='store_true')
    labels=parser.add_mutually_exclusive_group()
    labels.add_argument('--r17', action='store_true', help='expect the R17 enhanced PC trial')
    labels.add_argument('--r16', action='store_true', help='expect the R16 enhanced PC trial')
    labels.add_argument('--r15', action='store_true', help='expect the R15 side-resource PC trial')
    args = parser.parse_args()
    try:
        data = review(args.folder, edition=SIDE[2] if args.r17 else SIDE[1] if args.r16 else SIDE[0] if args.r15 else EDITION)
    except ERRORS:
        print('HOLD - invalid or incomplete local evidence')
        return 1
    print(brief(data) if args.brief else json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False))
    return 2  # Evidence only. No success code for an install workflow.


if __name__ == '__main__':
    sys.exit(main())
