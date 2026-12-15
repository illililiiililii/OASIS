"""Pair read-only controller and idle samples with actual LCD changes."""
import json
from pathlib import Path
from hashlib import sha256
import sys
from av13_report import report


def interval(a,b):
    rate = a['rate']
    if rate != b['rate'] or rate <= 0:
        raise ValueError('Clock switch')
    def d(key):
        value = b[key] - a[key]
        if value < 0:
            raise ValueError('Reset in '+key)
        return value
    if d('idle')>d('units') or abs(d('units')*32768/rate - d('ticks'))>1:
        raise ValueError('Clock inconsistency')
    return dict(start=a['event'], end=b['event'], wall_ms=round(1000*d('t'),2),
                process_ms=round(1000*d('cpu'),2),
                guest_ms=round(1000*d('ticks')/32768,2),
                idle_advance_ms=round(1000*d('idle')/rate,2),
                other_units=d('units')-d('idle'), wakes=d('wakes'),
                sampled_polls=d('polls'), poll_ms=round(1000*d('poll_seconds'),2),
                cmd=d('cmds'), reads=d('read_cmds'), bytes=d('read'),
                pending_samples=d('pending_polls'), pending_end=b['pending_bytes'],
                issued=d('sent'), acknowledged=d('acks'))


def inspect(root):
    rows=list(map(json.loads,(root/'virtual-phone.av13.jsonl').read_bytes().splitlines()))
    on,off=report(rows)
    if not on['two_new_samples']:
        raise ValueError('Rear LCD not verified')
    status=json.loads((root/'virtual-phone.json').read_bytes())
    cycle,=status['cycles']
    if not (status['stop']=='guest_stopped' and cycle['mutual_tls'] and cycle['display_released']
            and cycle['camera_resumed'] and cycle['touch_cases_passed'] and status['stock_ui_restored']
            and cycle['frames_sent']==cycle['frames_acked'] and status['field_neon_states']==[0]):
        raise ValueError('Session incomplete')
    start=next(i for i,r in enumerate(rows) if r['event']=='on')
    end=next(i for i,r in enumerate(rows) if r['event']=='off')
    data=rows[start:end]
    a=data[0]
    def first(event):
        return next(r for r in data if r['event']==event)
    if a.get('provider_rva') and a['sent']!=a['acks']+1:
        raise ValueError('Active trigger without input pending')
    timings=cycle['frame_timing']
    if len(timings)!=cycle['frames_sent'] or len(timings)<37:
        raise ValueError('Incomplete sequence')
    def signature(n):
        return sha256(b''.join(bytes.fromhex(t['h264_sha256']) for t in timings[:n])).hexdigest()
    if signature(36)!='e1909d829a33b68c341cba4cf6e5c888bcd65ac36af46bf21f53c25703abaf4d':
        raise ValueError('Not the reference stream')
    trace=[r for r in rows[end:] if r['event'].startswith('touch_')]
    touch=None
    if trace:
        if [r['event'] for r in trace]!=['touch_queued','touch_up_received','touch_green_lcd']:
            raise ValueError('Incomplete return probe')
        queued,up,lcd=trace
        if up['sent']>=lcd['acks'] or queued['ticks']<rows[end]['ticks']+int(cycle['camera_return_projection_ms']*32.768)-1:
            raise ValueError('No new response after blue return')
        touch=dict(up=interval(queued,up),feedback=interval(queued,lcd))
    io = []
    for r in data:
        if r['event'].startswith(('mmc_', 'uart_')):
            io.append(dict(**interval(a,r),**{k:r[k] for k in ('mode','sector','count','status') if k in r}))
    return dict(controller=io,input37_sha256=signature(37),touch_after_blue=touch,
                ack36_mean_ms=round(sum(t['ack_ms'] for t in timings[:36])/36,2),
                to_receiver=interval(a,first('rx_on')),to_system=interval(a,first('sys')),
                to_yield=interval(a,first('yield')),trigger_rva=a.get('provider_rva'), sent=a['sent'], acks=a['acks'],
                first_lcd=interval(a,first('lcd')),numbers=on['numbers'],
                initialization=interval(first('open'),first('init')),
                focus_return_guest_ms=cycle['camera_return_focus_ms'],
                lcd_return_guest_ms=cycle['camera_return_projection_ms'],
                segments=[interval(l,r) for l,r in zip(data,data[1:])])


def repeated(root):
    rows=list(map(json.loads,(root/'virtual-phone.av13.jsonl').read_bytes().splitlines()))
    groups=report(rows)
    status=json.loads((root/'virtual-phone.json').read_bytes())
    cycle,=status['cycles']
    if not (len(groups)==4 and status['stock_ui_restored'] and cycle['touch_cases_passed']
            and cycle['mutual_tls'] and cycle['display_released'] and cycle['camera_resumed']
            and status['stop']=='guest_stopped' and cycle['frames_sent']==cycle['frames_acked']):
        raise ValueError('Incomplete repeated run')
    timings=cycle['frame_timing']
    if (status['field_neon_states']!=[0] or len(timings)!=cycle['frames_sent'] or
        sha256(b''.join(bytes.fromhex(t['h264_sha256']) for t in timings[:37])).hexdigest()!=
        'ed4c268f0018530e14df84d618744604949cabc495bc13fb82fd9b124000bc3f'):
        raise ValueError('Repeated trial changed input or NEON state')
    markers=[r['event'] for r in rows if r['event'] in ('on','off','between_green','return_blue')]
    if markers!=['on','off','return_blue','between_green','on','off','return_blue']:
        raise ValueError('Missing fresh feedback')
    windows=[]
    for i,row in enumerate(rows):
        if row['event']!='on':
            continue
        seq=rows[i:next(j for j in range(i+1,len(rows)) if rows[j]['event']=='return_blue')+1]
        item=groups[len(windows)*2]
        if not item['two_new_samples'] or not row['provider_rva'] or row['sent']!=row['acks']+1:
            raise ValueError('Unverified reverse')
        def get(event):
            return next(r for r in seq if r['event']==event)
        off=get('off')
        if seq[-1]['acks']<=off['acks']:
            raise ValueError('No new ACK after reverse')
        windows.append(dict(numbers=item['numbers'],sent=row['sent'],acks=row['acks'],
                            pages=[dict(lba=r['lba'],count=r['count'],matched=r['matched'])
                                   for r in seq if r['event']=='page_read'],
                            durations={k:interval(row,get(k)) for k in
                                       ('uart_last','rx_on','sys','yield','open','init','lcd')},
                            blue=interval(off,seq[-1])))
    return windows


if __name__=='__main__':
    print(json.dumps({p.name:inspect(p) for p in map(Path,sys.argv[1:])},indent=2))


def stalled(root):
    """Describe one specific negative outcome, never count a stopped guest as success."""
    log=root/'virtual-phone.av13.jsonl'
    rows=list(map(json.loads,log.read_bytes().splitlines()))
    status=json.loads((root/'virtual-phone.json').read_bytes())
    cycle,=status['cycles']
    def unique(name):
        row,=[r for r in rows if r['event']==name]
        return row
    on=unique('on')
    off=unique('off')
    req=unique('mmc_read_request')
    err=unique('mmc_short-result')
    end=unique('mmc_deadline')
    last,=[r for r in rows if r['event']=='uart_last' and r['ticks']<off['ticks']]
    serial=(root/'virtual-phone.serial.log').read_bytes()
    if not (on['ticks']<=last['ticks']<req['ticks']<=err['ticks']<off['ticks']<end['ticks']
            and req['mode']=='short' and req['sector']==469699 and req['count']==8
            and err['status']==0x108001 and end['fired'] and not end['waiting']
            and req['read']==end['read'] and req['read_cmds']<=end['read_cmds']
            and end['frames']==on['frames']==0 and on['sent']==37 and on['acks']==36
            and on['provider_rva'] and cycle['mutual_tls'] and status['stop']=='guest_stopped'
            and status['camera_error']=='No native focus response to virtual reverse gear'
            and serial.count(b'MMCHS_STAT_DTO | MMCHS_STAT_DCRC Error = State : 0x108001')==1
            and not any(r['event'] in ('capture','lcd','mmc_retry','yield') for r in rows)):
        raise ValueError('Different failure, review trace manually')
    return dict(outcome='FAIL',trace_sha256=sha256(log.read_bytes()).hexdigest(),
                error=status['camera_error'],restored=status['stock_ui_restored'],
                durations={r['event']:interval(on,r) for r in (last,req,err,off,end)},
                observations=end.get('observations'),sites=[
                    {k:v for k,v in r.items() if k in
                     ('rva','same_stack','n','result','timeout','registers','dma_enabled','ticks')}
                    for r in rows if r['event']=='driver_site'])
