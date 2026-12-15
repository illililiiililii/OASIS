"""Classify a negative VID_INIT and verified CE software fall-through independently."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from av13_report import report
from av14_report import inspect, interval


def audit(p):
    raw=(p/'virtual-phone.json').read_bytes()
    run=json.loads(raw)
    c,=run['cycles']
    timings=c['frame_timing']
    source=sha256(b''.join(bytes.fromhex(r['h264_sha256']) for r in timings[:36])).hexdigest()
    if not (source=='e1909d829a33b68c341cba4cf6e5c888bcd65ac36af46bf21f53c25703abaf4d'
            and len(timings)==c['frames_sent']==c['frames_acked']
            and all(c[k] for k in ('mutual_tls','camera_resumed','touch_cases_passed','display_released'))
            and run['field_log_complete'] and not run['field_log_malformed_lines']
            and run['field_neon_states']==[0] and run['field_video_modes']==[88]
            and run['stop']=='guest_stopped' and run['stock_ui_restored'] and run['ddraw_presented']):
        raise ValueError('incomplete or mismatched CE run')
    driver=(p/'virtual-phone.dsp15.jsonl').read_bytes()
    events=list(map(json.loads,driver.splitlines()))
    if any(r['event'] in ('unmatched','truncated','unreadable') for r in events):
        raise ValueError('incomplete driver evidence')
    init,=[r for r in events if r.get('op')=='0x220808']
    sub,=[r for r in events if r['event']=='submit']
    result,=[r for r in events if r['event']=='init-result']
    if not (init['size']==556 and (sub['cmd'],sub['tx'],sub['rx'])==('0xa00',4,60)
            and result['result']=='0x80004005' and init['ticks']<=sub['ticks']<=result['ticks']):
        raise ValueError('different VID path')
    log=(p/'field-diagnostics.log').read_text()
    def counted(token):
        counters=re.findall(r'(?m)^\d+ '+token+r' (\d+) (\d+)\s*$',log)
        if not counters:
            raise ValueError(token)
        return [sum(map(int,column)) for column in zip(*counters)]
    if counted('vid_init_try_ok')!=[1,0] or counted('vid_decode_try_ok')!=[0,0]:
        raise ValueError('unexpected counters')
    uart=(p/'virtual-phone.serial.log').read_bytes()
    off=0
    for message in (b'DSP buffers quarantined',b'FF10: opened scalar',b'FF10: first 800x480',
                    b'DirectDraw UYVY output presented',b'FF10: DD accepted I420',b'FF10: closed'):
        off=uart.index(message,off)+len(message)
    scan=json.loads((p/'virtual-phone.ddraw-scanout.json').read_bytes())
    if (scan['status'],scan['width'],scan['height'],scan['uyvy_planes'])!=('captured',800,480,1):
        raise ValueError('missing scanout')
    rows=list(map(json.loads,(p/'virtual-phone.av13.jsonl').read_bytes().splitlines()))
    on,finish=report(rows)
    lcd=[r for r in rows[rows.index(next(r for r in rows if r['event']=='on')):
                         rows.index(next(r for r in rows if r['event']=='off'))] if r['event']=='lcd']
    if not on['two_new_samples']:
        # Only identify this exact UART interruption. Never invent an opening
        # timestamp, or count the incomplete stage trace as a camera pass.
        if (on['missing_or_unordered']!='open' or len(lcd)!=2 or
                len(set(on['numbers']))!=2 or lcd[0]['frames']>=lcd[1]['frames'] or
                not re.search(rb'RearView CheReadDMA failed[^\n]*\nReadDMA with count[^\n]*\nDebug here\s+ckVideoStatus CreateFile_CAM1',uart)):
            raise ValueError('missing or unclassified camera evidence')
    out=dict(run_sha256=sha256(raw).hexdigest(),driver_sha256=sha256(driver).hexdigest(),
             vid_init_ticks=result['ticks']-init['ticks'],vid_decode_submissions=0,
             frames_acked=len(timings),first36_host_ack_ms=round(sum(t['ack_ms'] for t in timings[:36])/36,3),
             i420_to_uyvy=True,gdi_transition=b'FF10: GDI fallback' in uart,
             ddraw_present_logs=uart.count(b'DirectDraw UYVY output presented'),
             camera_numbers=on['numbers'],camera_first=next(r for r in on['timeline'] if r['event']=='lcd'),
             return_guest_ms=c['camera_return_projection_ms'])
    out['camera_full_trace']=on['two_new_samples']
    out['missing_or_unordered']=on['missing_or_unordered']
    if on['two_new_samples'] and any(r['event']=='touch_queued' for r in rows):
        out['post_touch']=inspect(p)['touch_after_blue']['feedback']
    elif not on['two_new_samples']:
        off=next(r for r in rows if r['event']=='off')
        queued,up,green=[r for r in rows if r['event'].startswith('touch_')]
        if ([r['event'] for r in (queued,up,green)]!=['touch_queued','touch_up_received','touch_green_lcd']
                or up['sent']>=green['acks'] or queued['ticks']<off['ticks']+int(c['camera_return_projection_ms']*32.768)-1):
            raise ValueError('incomplete touch response')
        out['post_touch']=interval(queued,green)
    return out


if __name__=='__main__':
    print(json.dumps({p.name:audit(p) for p in map(Path,sys.argv[1:])},indent=2))
