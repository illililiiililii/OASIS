"""Classify a deliberately interrupted presentation without crediting it as AA."""
from hashlib import sha256

BLACK_RGB = sha256(bytes(800*480*3)).hexdigest()
SUPPRESSED = b'VID24 packed presentation suppressed.'


def audit(info, field, uart, seq):
    """Return the non-AA scanout class only after checking the entire transition."""
    def require(condition, why):
        if not condition:
            raise ValueError('reverse: '+why)

    events = info['reverse']['events']
    rows = info['observations']
    row = rows[seq-1]
    n = len(rows)
    counts = {}
    for line in field.decode('ascii').splitlines():
        parts = line.split()
        if len(parts) == 4:
            _, name, a, b = parts
            if name in ('display_dropped_suppressed','ddraw_submit_ok','vid_fail_sw_pictures',
                        'vid_return_ok_unknown','bgra_gdi_ms','video_focus','perf_ms_frames'):
                counts.setdefault(name,[]).append((int(a),int(b)))
    def totals(name):
        require(name in counts, 'missing field '+name)
        return tuple(map(sum, zip(*counts[name])))

    require(info['independent_dsp'] and info['released'] and info['tls'] and
            info['sent']==info['acks']==info['uart_acks']==n and
            info['irq26']==info['acknowledged']==info['received']==len(info['transactions']),
            'incomplete transport or mailbox')
    require(totals('vid_fail_sw_pictures')==(0,0) and totals('vid_return_ok_unknown')==(1,0),
            'software switch or unknown release')
    require([a for a,b in counts.get('video_focus',())]==[1,2,1], 'focus sequence')
    require(totals('bgra_gdi_ms')==(0,0), 'unexpected GDI conversion')
    dropped, hidden = totals('display_dropped_suppressed')
    require(dropped==0 and hidden in (0,1) and uart.count(SUPPRESSED)==hidden,
            'unexplained loss or suppression')
    require(totals('ddraw_submit_ok')==(n-hidden,n-hidden) and
            totals('perf_ms_frames')[1]==n-hidden, 'presentation accounting')
    require(all(r['reply']>r['submit'] and r['token_pa']==r['output_pa']+768000+32*(i%2)
                for i,r in enumerate(info['pictures'])), 'non-progress or token mismatch')
    if not hidden:
        return None
    require(row['reverse_active'] and row['ack']==seq and events[0]['acks']==seq-1
            and events[0]['tick'] < row['ticks'] < events[-3]['tick']
            and events[-2]['tick'] <= rows[seq]['ticks'], 'suppression outside preemption')
    require(not any(p['uyvy'] in {r['packed_sha256'] for r in info['pictures']}
                    for p in row['planes']), 'AA plane retained')
    lcd = row['lcd']
    require(lcd['status']=='captured' and (lcd['width'],lcd['height'])==(800,480),
            'missing LCD')
    if row['camera_number'] is not None and row['rear_frames']>events[0]['camera_frames']:
        return 'camera'
    require(not row['planes'] and lcd['uniform'] and row['rgb']==BLACK_RGB and
            row['rear_frames']==events[0]['camera_frames'] and
            row['ticks'] < next(e['tick'] for e in events if e['event']=='camera-visible'),
            'unidentified transition pixels')
    return 'blank-before-camera'
