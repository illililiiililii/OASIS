"""Pair read-only controller and idle samples with actual LCD changes."""
import json
from pathlib import Path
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
    return dict(trigger_rva=a.get('provider_rva'), sent=a['sent'], acks=a['acks'],
                first_lcd=interval(a,first('lcd')),numbers=on['numbers'],
                initialization=interval(first('open'),first('init')),
                focus_return_guest_ms=cycle['camera_return_focus_ms'],
                lcd_return_guest_ms=cycle['camera_return_projection_ms'],
                segments=[interval(l,r) for l,r in zip(data,data[1:])])


if __name__=='__main__':
    print(json.dumps({p.name:inspect(p) for p in map(Path,sys.argv[1:])},indent=2))
