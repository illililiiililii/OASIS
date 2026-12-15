"""OASIS correlated virtual-phone timing. Only the common 36 AUs before reverse."""
import json
from pathlib import Path
import statistics
from hashlib import sha256
import sys

def measure(folder):
    summary=json.loads((folder/'virtual-phone.json').read_bytes())
    c,=summary['cycles']
    assert all(summary[k] for k in ('stock_ui_restored','mutual_tls','ddraw_presented','camera_touch_suppressed','field_log_complete'))
    assert c['touch_cases_passed'] and c['display_released'] and c['camera_resumed']
    assert c['frames_acked']==c['frames_sent']==len(c['frame_timing'])>=36
    assert c['before_rgb']==[[252,0,0]]*3 and c['after_rgb']==[[0,254,0]]*3
    frames=c['frame_timing'][:36]
    events={}
    totals={}
    ram=[]
    busy=[]
    windows=[]
    for line in (folder/'field-diagnostics.log').read_text(encoding='ascii').splitlines():
        fields=line.split()
        if len(fields)!=4:
            continue
        _,event,i,value=fields
        if event=='system_busy_ms_ram_free':
            busy.append(int(i))
            ram.append(int(value))
        elif event=='perf_ms_frames':
            windows.append(int(i))
        elif event=='trace_dropped':
            assert int(i)==0
            totals['trace_count']=int(value)
        elif event.startswith('trace_'):
            row=events.setdefault(int(i),{})
            assert event not in row
            row[event]=int(value)
        elif event in ('rx_waits_ms','tls_chunks_ms','plain_copy_bytes_ms','aap_messages_ms','video_bytes_ack_ms'):
            totals[event]=totals.get(event,0)+int(value)
    assert totals['trace_count']==sum(map(len,events.values()))
    series={}
    def add(k,v):
        assert v>=0
        series.setdefault(k,[]).append(v)
    prior=None
    for i,f in enumerate(frames,4):
        e=events[i]
        for stage in ('assembly','push','ack'):
            add(stage,e['trace_'+stage+'_end']-e['trace_'+stage+'_begin'])
        for stage in ('decode','copy','send'):
            add(stage,e['trace_'+stage+'_cost'])
        add('host_ack',f['ack_ms'])
        add('guest_ack',f['guest_ticks']*1000/32768)
        if prior is not None:
            add('gap',e['trace_assembly_begin']-prior)
        prior=e['trace_ack_end']
    marks=[json.loads(s) for s in (folder/'virtual-phone.progress.jsonl').read_bytes().splitlines()]
    stamp={m['stage']:m.get('guest_ticks') for m in marks}
    if ram and len(windows)==len(busy) and sum(windows):
        totals.update(min_guest_free_bytes=min(ram),guest_busy_ms=sum(busy),guest_sample_ms=sum(windows))
    return dict(run=folder.name,pe=summary['ce_candidate_sha256'],
                inputs=sha256(b''.join(bytes.fromhex(f['h264_sha256']) for f in frames)).hexdigest(),
                ack_rate_hz={k:round(1000/statistics.mean(series[k]),4) for k in ('host_ack','guest_ack')},
                average_ms={k:round(statistics.mean(v),3) for k,v in series.items()},
                first_to_feedback_guest_ms=round((stamp['touch-feedback']-stamp['first-frame'])*1000/32768,3),
                down=c['queued_to_touch_down'][0],feedback_frame=c['feedback_frame'],
                whole_session=dict(totals,frames=c['frames_acked'],cpu=c['stream_host_cpu_seconds'],
                                   wall=c['stream_wall_seconds'],camera_return=c['camera_return_projection_ms']))

if __name__=='__main__':
    if not __debug__ or len(sys.argv)<2:
        raise ValueError('provide guest folders with assertions enabled')
    results=[measure(Path(arg)) for arg in sys.argv[1:]]
    assert len({r['inputs'] for r in results})==1
    assert len({tuple(sorted((k,v) for k,v in r['pe'].items() if k!='i30nav.dll')) for r in results})==1
    print(json.dumps(results,indent=2))
