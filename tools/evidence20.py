"""OASIS offline evidence check and per-session counters. No USB or viewer."""
import hashlib
import json
import re
from pathlib import Path
from statistics import median
from sys import argv

REPORT = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration'


def rows(file):
    return [json.loads(row) for row in (REPORT/file).read_text(encoding='utf-8-sig').splitlines()]


def recovery_times(timeline, expected):
    state = 'initial'
    delays = []
    start = None
    last = -1
    for tick, event in timeline:
        assert tick >= last
        last = tick
        if event == 'hide':
            assert state == 'live'
            state = 'hidden'
        elif 'projection yielded' in event:
            assert state == 'hidden'
            state = 'yielded'
        elif event == 'restore':
            assert state == 'yielded'
            start = tick
            state = 'waiting'
        elif 'projection resumed' in event:
            assert state in ('initial', 'waiting')
            state = 'grant'
        elif event == 'OASIS16 START request':
            assert state == 'grant'
            state = 'ready'
        elif event == 'present':
            assert state in ('live','ready')
            if state == 'ready' and start is not None:
                delays.append(tick-start)
            state = 'live'
    assert state == 'live' and len(delays) == expected
    return delays


def check_trial(metadata, record):
    assert record['retired'] and not record['error']
    assert record['interface']==0 and record['endpoints']==[129,1]
    assert record['stages']==['ClientHello sent','authenticated service discovery completed',
                              'FF10: first 800x480','FF10: DD accepted I420','FF10: closed']
    tags = [s.split(' ',1)[1] for s in metadata['markers'] if s[0].isdigit()]
    assert tags == ['route_stock_bt 1 1', 'local_goodbye 1 0', 'local_retired 1 0',
                    'projection_exit 12 1', 'usb_auth_end 0 2', 'usb_accessory_end 1 2']


def counters(raw):
    # Only full diagnostic rows. Do not equate two interface callbacks with two cable cycles.
    metrics = {'perf_ms_frames','decode_calls_ms','rx_waits_ms','tls_chunks_ms',
               'plain_copy_bytes_ms','aap_messages_ms','video_bytes_ack_ms',
               'ddraw_copy_send_ms','ddraw_submit_ok','rx_calls_bytes','system_busy_ms_ram_free'}
    sessions = []
    for line in raw.splitlines():
        match = re.fullmatch(rb'(\d+) (\w+) (\d+) (\d+)', line)
        if not match:
            continue
        tick, label, a, b = match.groups()
        key = label.decode('ascii')
        pair = [int(a),int(b)]
        if key=='usb_accessory_open':
            sessions.append(dict(tick=int(tick),callback_data=pair,windows=[]))
        elif sessions and key=='usb_accessory_end':
            sessions[-1]['end']=pair
        elif sessions and key in metrics:
            windows=sessions[-1]['windows']
            if key=='perf_ms_frames':
                windows.append({})
            assert windows and key not in windows[-1]
            windows[-1][key]=pair
    for row in sessions:
        windows=row.pop('windows')
        if windows:
            assert all(set(w)==metrics for w in windows)
            row['sum']={k:[sum(w[k][i] for w in windows) for i in (0,1)]
                        for k in sorted(metrics-{'system_busy_ms_ram_free'})}
            row['min_free']=min(w['system_busy_ms_ram_free'][1] for w in windows)
            row['busy_ms']=sum(w['system_busy_ms_ram_free'][0] for w in windows)
            assert row['sum']['ddraw_submit_ok']==[row['sum']['perf_ms_frames'][1]]*2
    return dict(sha256=hashlib.sha256(raw).hexdigest(),sessions=sessions)


def audit():
    external=rows('external20.jsonl')
    assert len(external)==20
    for i in range(10):
        item=external[2*i+1]
        check_trial(external[2*i],item)
        assert item['handle']=='external' and item['cycle']==i+1 and item['presented']==5
    meta,timeline,held=rows('hide20.log')
    check_trial(meta,held)
    assert held['handle']=='hold' and held['presented']==sum(label=='present' for _,label in timeline)
    times=recovery_times(timeline,10)
    # Scope this observation to the saved trace. A late STOP requires a separate trial.
    assert [e for _,e in timeline if e in ('hide','restore') or 'STOP' in e] == [
        'hide', 'OASIS16 STOP other', 'restore']*10
    runs=rows('throughput20.jsonl')
    assert len(runs)==10 and len(runs[0]['lengths'])==36
    summary={}
    for name in ('fixed19','small19','large20'):
        group=[x for x in runs[1:] if x['name']==name]
        assert len(group)==3 and all(x['ack_count']==36 for x in group)
        assert len({x['dll'] for x in group})==1
        summary[name]={k:median(x[k] for x in group) for k in ('active_s','cpu_s','ack_hz','peak','requests')}
    return dict(external_cycles=10,restore_ms=times,medians=summary)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    result=audit()
    if len(argv)>1:
        result['guest19c']=counters(Path(argv[1]).read_bytes())
    print(json.dumps(result,indent=2))
