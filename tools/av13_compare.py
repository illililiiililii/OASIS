"""Aggregate lab telemetry without treating ACK as presentation or emulation as hardware."""
from hashlib import sha256
from statistics import median
from pathlib import Path
import json
import sys
from av13_report import report
from av9_lcd import camera_number
from PIL import Image


def collect(root):
    status=json.loads((root/'virtual-phone.json').read_bytes())
    if (status['stop']!='guest_stopped' or status['boot_clock_mhz']!=4.5 or
            status['usb_clock_mhz']!=16 or status['nominal_fps']!=15 or
            status['field_log_incomplete_samples'] or status['field_log_malformed_lines']):
        raise ValueError('Wrong profile or incomplete trace')
    cycle,=status['cycles']
    if not (cycle['mutual_tls'] and cycle['touch_cases_passed'] and cycle['display_released']
            and cycle['camera_resumed'] and status['stock_ui_restored'] and status['field_log_complete']
            and status['field_video_modes']==[68] and status['field_neon_states']==[0]):
        raise ValueError('Incomplete session: '+str(root))
    serial=(root/'virtual-phone.serial.log').read_bytes()
    if (serial.count(b'FF10: closed')!=1 or
            serial.count(b'FF10: opened scalar')+serial.count(b'FF10: open fallback')!=1 or
            (b'FF10: open fallback' in serial and b'FF10: DD accepted' in serial)):
        raise ValueError('Ambiguous session')
    mode='h264bsd' if b'FF10: open fallback' in serial else (
        'packed' if b'FF10: DD accepted UYVY' in serial else 'planar' if b'FF10: DD accepted I420' in serial else None)
    if (not mode or (mode=='h264bsd')==(b'FF10: opened scalar' in serial) or
            (b'FF10: DD accepted I420' in serial and b'FF10: DD accepted UYVY' in serial)
            or b'FF10: quarantined' in serial):
        raise ValueError('Decoder ambiguous')
    if b'FF10: lost reference' in serial or b'FF10: first fallback' in serial:
        raise ValueError('Decoder changed')
    if b'route_stock_bt 1 1' not in (root/'field-diagnostics.log').read_bytes():
        raise ValueError('Wrong audio route')
    samples=[]
    for line in (root/'field-diagnostics.log').read_text().splitlines():
        stamp,key,x,y=line.split()
        if key=='perf_ms_frames':
            samples.append({})
        if samples and key in ('perf_ms_frames','system_busy_ms_ram_free','decode_calls_ms',
                'ddraw_submit_ok','ddraw_copy_send_ms','rx_waits_ms','tls_chunks_ms',
                'aap_messages_ms','video_bytes_ack_ms','pcm_rx_queued_bytes'):
            if key in samples[-1]:
                raise ValueError('Duplicate metric')
            samples[-1][key]=(int(x),int(y))
    if not samples or len(samples)!=status['field_log_complete_samples']:
        raise ValueError('Field interval mismatch')
    def total(key,col):
        return sum(sample[key][col] for sample in samples)
    count=total('decode_calls_ms',0)
    if not count or any(r['system_busy_ms_ram_free'][0]>r['perf_ms_frames'][0] for r in samples):
        raise ValueError('Invalid busy time or frame count')
    prefix=[]
    for sample in samples:
        prefix.append(sample)
        if sum(r['ddraw_submit_ok'][0] for r in prefix)>=36:
            break
    def initial(key,col):
        return sum(s[key][col] for s in prefix)
    initial_cost=None
    if initial('ddraw_submit_ok',1)==initial('ddraw_submit_ok',0)==36:
        initial_cost={name:round(initial(key,col)/36,2) for name,key,col in (
            ('decode','decode_calls_ms',1),('copy','ddraw_copy_send_ms',0),
            ('send','ddraw_copy_send_ms',1),('ack','video_bytes_ack_ms',1))}
    timing=cycle['frame_timing']
    if total('ddraw_submit_ok',0)!=len(timing) or total('pcm_rx_queued_bytes',1)!=0:
        raise ValueError('Wrong submission count or active USB output')
    if not timing or len(timing)!=cycle['frames_sent'] or len(timing)!=cycle['frames_acked']:
        raise ValueError('Packet mismatch')
    edges=report(list(map(json.loads,(root/'virtual-phone.av13.jsonl').read_bytes().splitlines())))
    on,off=edges
    lcd=[r for r in on['timeline'] if r['event']=='lcd']
    with Image.open(root/'virtual-phone-rear-camera-1.png') as image:
        sampled=camera_number(image.convert('RGB'))
    if sampled is None:
        raise ValueError('Unrecognized camera sample')
    if len(edges)!=2 or on['missing_or_unordered'] is not None:
        raise ValueError('Missing rear path')
    progress=list(map(json.loads,(root/'virtual-phone.progress.jsonl').read_bytes().splitlines()))
    visible,=[s for s in progress if s['stage']=='camera-projection-visible']
    black=[s['acks'] for s in progress if s['stage']=='camera-return-probe' and
           s['pixels']==[[0,0,0]]*3]
    wall=cycle['stream_wall_seconds']
    result=dict(mode=mode,inputs=len(timing),prefix_decode_calls=initial('decode_calls_ms',0),initial_36_ms=initial_cost,stream_host_s=wall,
        stream_host_cpu_s=cycle['stream_host_cpu_seconds'],stream_guest_s=cycle['stream_guest_seconds'],
        ack_per_host_s=round(len(timing)/wall,3),touch_wall_ms=median(r['wall_ms'] for r in cycle['queued_to_touch_down']),
        focus=cycle['startup_audio_focus'],dd_pass=total('ddraw_submit_ok',1),
        dd_attempt=total('ddraw_submit_ok',0),intervals=len(samples),calls=count,
        min_guest_free=min(r['system_busy_ms_ram_free'][1] for r in samples),
        system_busy_pct=round(100*total('system_busy_ms_ram_free',0)/total('perf_ms_frames',0),2),
        snapshot_number=sampled,black_probe_acks=black,visible_at_ack=visible["acks"],trace_numbers=on['numbers'],
        gdi_fallback_seen=b'FF10: GDI fallback' in serial,
        payload_bytes_per_dd=768000 if mode=='packed' else 576000,
        per_input_guest_ms={name:round(total(key,col)/len(timing),2) for name,key,col in (
            ('decode','decode_calls_ms',1),('usb_wait','rx_waits_ms',1),('tls','tls_chunks_ms',1),
            ('aap','aap_messages_ms',1),('copy','ddraw_copy_send_ms',0),('send','ddraw_copy_send_ms',1),
            ('ack','video_bytes_ack_ms',1))},
        pcm_queued=total('pcm_rx_queued_bytes',1),two_rear_samples=on['two_new_samples'],
        rear_lcd=lcd,focus_return_ms=cycle['camera_return_focus_ms'],
        projection_return_ms=cycle['camera_return_projection_ms'])
    if not result['two_rear_samples'] or result['initial_36_ms'] is None:
        raise ValueError('Missing LCD samples or unaligned prefix')
    result['matched_packet_times']=[
        [item['ack_ms'],item['guest_ticks']] for item in timing[:36]]
    return result,timing


def compare(roots):
    rows,traces=zip(*(collect(root) for root in roots))
    if {r['mode'] for r in rows}!={'h264bsd','planar','packed'} or len(rows)!=3:
        raise ValueError('Need each route exactly once')
    same=[i for i,items in enumerate(zip(*traces)) if len({v['h264_sha256'] for v in items})==1]
    # The phone extends the stream until blue feedback is visible after reverse.
    # Pin the 36 source pictures and exclude this variable recovery tail.
    if same[:36]!=list(range(36)):
        raise ValueError('Unequal 36-packet source streams')
    same=same[:36]
    for row,trace in zip(rows,traces):
        row['matched_mean_ack_ms']=round(sum(trace[i]['ack_ms'] for i in same)/len(same),2)
        row['matched_guest_mean_ack_ms']=round(sum(trace[i]['guest_ticks'] for i in same)*1000/32768/len(same),2)
        row['matched_median_ack_ms']=median(trace[i]['ack_ms'] for i in same)
    return dict(matched_indices=same,packet_time_columns=['ack_wall_ms','guest_ticks_32768Hz'],
        source_hashes=[traces[0][i]['h264_sha256'] for i in same], input_sha256=sha256(b''.join(
        bytes.fromhex(traces[0][i]['h264_sha256']) for i in same)).hexdigest(),routes=rows)


if __name__=='__main__':
    print(json.dumps(compare(list(map(Path,sys.argv[1:]))),indent=2))
