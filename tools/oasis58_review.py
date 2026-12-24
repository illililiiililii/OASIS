"""Summarize only counters; do not export screenshots or packet payloads."""
import ast
import json
from pathlib import Path
import sys

from oasis57_review import video_balance
from oasis62_map import valid_transition


def retirement60(rows):
    """PC event audit only. Display does not establish buffer return or bus idle."""
    seq = last_retire = visible = receipts = 0
    decoder = None
    errors = []
    for row in rows:
        event = row['event']
        if event == 'start58':
            decoder, seq = row.get('decoder'), 0
        if event != 'ack':
            continue
        receipts += 1
        if decoder != 'dsp' or row['seq'] <= seq:
            errors.append('decoder/sequence')
        seq = row['seq']
        if not (last_retire <= row['submit'] <= row['reply'] <= row['irq_ack']
                <= row['retired'] <= row['ticks']):
            errors.append('order')
        last_retire = row['retired']
        if row['missing'] or not row['fenced'] or row['size'] != row['consumed']:
            errors.append('completion')
        if row['lcd']['visible']:
            visible += 1
            if not row.get('packed_sha256') or row['packed_sha256'] != row['lcd'].get('plane_sha256'):
                errors.append('plane')
    end = rows[-1] if rows and rows[-1]['event'] == 'end' else {}
    balanced = bool(end.get('released') and end.get('received') == end.get('acknowledged')
                    and end.get('pictures') == end.get('retired') and end.get('retired', -1) >= receipts)
    return dict(receipts=receipts, visible=visible, errors=errors, balanced=balanced)


def pictures61(rows):
    """Reconcile *all* PC DSP slots, including startup fills and unshown handoffs."""
    visible = hidden = transitions = fills = unknown = seen = base = 0
    decoder = None
    errors = []
    dmb_pending = in_dmb = False
    primary = None
    painting = False
    layers = setup = pending = header = initial = raw = None
    waiting_clear = False
    stream = None
    stopped = 0
    cancelled = False
    for r in rows:
        event = r['event']
        if event == 'start58':
            primary = None
        if event == 'primary61' and not r.get('at_failure'):
            primary = r['primary']
        if event == 'layers':
            layers = r
        if dmb_pending and event in ('nav', 'start58', 'rear', 'end', 'fm', 'dmb'):
            if (event != 'nav' or r.get('dmb') is not True or r.get('planes') != 0
                    or r.get('geometry75') != []
                    or r.get('unresolved') != 0):
                errors.append('unfinished DMB paint')
            dmb_pending = False
        if event in ('dmb', 'nav', 'start58', 'rear', 'end', 'fm'):
            in_dmb = event == 'dmb'
        if event == 'no-target61' and r.get('owner') == 'dmb':
            if (not in_dmb or dmb_pending or not layers or not primary or r.get('no_target') is not True
                    or r.get('matches_start') is not True or 'ticks' not in r
                    or layers.get('ticks') != r['ticks']
                    or not (primary == r.get('primary') == layers.get('primary') == layers.get('lcd'))
                    or layers.get('pictures') != r.get('pictures') or decoder != 'dsp'):
                errors.append('unverified DMB base')
            dmb_pending = True
        if event == 'capture74':
            from oasis74_camera import acquired, setup_plane, setup_witness
            isp = r['isp']
            if r['edge'] == 'request':
                initial, raw, setup = isp, None, None
            if initial and isp['frames'] == initial['frames'] and setup_plane(r['planes']):
                raw = setup_plane(r['planes'])
            if r['edge'] == 'preroll':
                setup = setup_witness(initial, raw, isp, r['planes'])
            elif pending and acquired(pending, isp, r['planes']):
                pending = None
        if waiting_clear and event in ('clear','start58','end','rear','fm'):
            if pending or event != 'clear' or r.get('numbers',0)<2:
                errors.append('unconfirmed camera')
            waiting_clear = False
        if event == 'fm-header-check74':
            if not header or r.get('header') != header or not r.get('complete'):
                errors.append('unconfirmed FM header')
            header = None
        if painting and event in ('nav','start58','fm','rear','end'):
            if header or event != 'nav' or not r.get('fm') or r.get('planes') or r.get('unresolved'):
                errors.append('unfinished FM paint')
            painting = False
        if event == 'start58':
            decoder, base = r['decoder'], seen
            stream = r.get('stream')
            cancelled = False
            if r.get('base',seen) != seen:
                errors.append('stream boundary')
        elif event == 'stop-retired72':
            # A STOP can retire one submitted job with no ACK or LCD update.
            order = [r.get(k) for k in ('submit', 'reply', 'irq', 'released_at', 'ticks')]
            if (decoder != 'dsp' or cancelled or not stream or r.get('epoch') != stream
                    or r.get('pictures') != seen+1 or r.get('seq') != seen+1-base
                    or not all(type(t) is int and t >= 0 for t in order)
                    or order != sorted(order)):
                errors.append('stop retirement')
                continue
            cancelled = True
            seen += 1
            stopped += 1
        elif event in ('ack','no-target61','unverified-primary61') or event.endswith('-transition'):
            if cancelled:
                errors.append('picture after STOP')
            fill = int(event=='ack' and bool(r.get('retry')))
            fills += fill
            seen += 1 + fill
            if decoder!='dsp' or r.get('pictures')!=seen or r.get('seq')!=seen-base:
                errors.append('sequence')
            if event=='ack' and r['lcd']['visible']:
                visible+=1
            elif event=='no-target61' and r.get('matches_start') is True:
                hidden+=1
            elif event == 'rear-preroll-transition':
                from hashlib import sha256
                lcd = r.get('lcd72', {})
                if (setup and (not pending or pending == setup) and r.get('owner') == 'rear'
                        and r.get('no_target72') and r.get('planes') == lcd.get('overlays') == 1
                        and 'vid' not in lcd and lcd.get('lcd_rgb') == sha256(bytes(1152000)).hexdigest()):
                    transitions += 1
                    pending, waiting_clear = setup, True
                else:
                    unknown += 1
                setup = None
            elif event == 'fm-header-transition':
                from oasis68_planes import FM_BODY74
                lcd = r.get('lcd72', {})
                if (layers and layers.get('ticks') == r.get('ticks') and layers.get('pictures') == seen
                        and r.get('owner') == 'fm' and r.get('planes') == lcd.get('overlays') == 0
                        and r.get('no_target72') and 'vid' not in lcd
                        and lcd.get('lcd_rgb') == layers.get('primary') == layers.get('lcd')
                        and r.get('body') == FM_BODY74 and r.get('header')
                        and header in (None, r['header'])):
                    transitions += 1
                    header = r['header']
                    painting = True
                else:
                    unknown += 1
            elif event == 'fm-covered-transition':
                from oasis68_planes import TRANSITION72
                lcd = r.get('lcd72', {})
                if (layers and layers.get('ticks') == r.get('ticks') and layers.get('pictures') == seen
                        and r.get('owner') == 'fm' and r.get('planes') == lcd.get('overlays') == 1
                        and lcd.get('vid') == 2 and lcd.get('dsp_matches_plane') is True
                        and lcd.get('plane_matches_lcd') is False and lcd.get('visible') is False
                        and lcd.get('lcd_rgb') == layers.get('primary') == layers.get('lcd') == TRANSITION72):
                    transitions += 1
                    painting = True
                else:
                    unknown += 1
            elif event == 'fm-paint-transition':
                from oasis68_planes import TRANSITION72
                lcd = r.get('lcd72', {})
                if (r.get('owner') == 'fm' and r.get('no_target72') and r.get('planes') == 0
                        and lcd.get('lcd_rgb') == TRANSITION72 and lcd.get('overlays') == 0):
                    transitions += 1
                    painting = True
                else:
                    unknown += 1
            elif valid_transition(r):
                transitions+=1
            elif event in ('blank-transition','camera-transition','held-transition',
                           'fm-transition','dmb-transition'):
                transitions+=1
            else:
                unknown+=1
    if dmb_pending:
        errors.append('missing DMB confirmation')
    if waiting_clear:
        errors.append('missing camera release')
    if painting:
        errors.append('unfinished FM paint')
    if not rows or rows[-1].get('pictures')!=seen or rows[-1].get('retired')!=seen:
        errors.append('inventory')
    return dict(visible=visible,hidden=hidden,transitions=transitions,fills=fills,
                unknown=unknown,seen=seen,errors=errors, **({'stopped':stopped} if stopped else {}))


def anomalies61(rows):
    """Don't let matched IRQ/retirement counts mask a failed display or aborted run."""
    failures = []
    if not rows or rows[-1].get('event') != 'end':
        return ['incomplete']
    end = rows[-1]
    if end.get('reason') not in ('cycle', 'target', 'authenticated local exit') or end.get('stop') == 'guest_error':
        failures.append('termination')
    if any((r['event']=='map62-transition' and not valid_transition(r)) or
           r['event'].startswith('unverified') or
           (r['event']=='no-target61' and r.get('matches_start') is not True) or
           (r['event'] in ('ack','sw58') and not r['lcd']['visible']) for r in rows):
        failures.append('scanout')
    if any(r['event']=='clear' and r.get('numbers',0)<2 or
           r['event']=='nav' and (r.get('unresolved') or not (r.get('fm') or r.get('dmb'))) for r in rows):
        failures.append('interruption')
    if not any(r['event'] in ('ack','sw58') and r['lcd']['visible'] for r in rows):
        failures.append('no visible output')
    return failures


def primary_only(rows):
    """Attribution only. This is NOT authorization to pass an unknown source picture."""
    out = []
    for index,cur in enumerate(rows[1:],1):
        if cur['event']!='unverified-transition':
            continue
        prev=rows[index-1]
        if (index>=2 and prev['event']=='source-sample' and prev['ticks']==cur['ticks']
                and prev['pictures']==cur['pictures'] and prev['sha256']==rows[index-2].get('lcd')):
            prev=rows[index-2]
        same = (prev['event']=='layers' and cur['owner'] in ('fm','dmb') and cur['planes']==0
                and prev['ticks']==cur['ticks'] and prev['pictures']==cur['pictures']
                and prev['primary'] and prev['primary']==prev['lcd'])
        out.append(dict(seq=cur['seq'],primary_only=bool(same)))
    return out


def scanout_runs(rows):
    """Never combine pictures across a manual NAVI/surface restart."""
    runs=[]
    for row in rows:
        if row['event']=='start58':
            runs.append(dict(mode=row['decoder'],shown=0))
        elif row['event'] in ('sw58','ack') and row['lcd']['visible']:
            if not runs or runs[-1]['mode']!=('sw' if row['event']=='sw58' else 'dsp'):
                raise ValueError('LCD without matching START')
            runs[-1]['shown']+=1
    return runs


def inputs59(events, rows, lines):
    """Bound observations by release, the next source change or a new touch."""
    limits=[r['ticks'] for r in rows if r['event'] in ('rear','fm','dmb','nav','detach')]
    limits.extend(int(line.split()[-1]) for line in lines if line.startswith(
        ('rear ','operator radio ','operator dmb ','operator menu ','operator nav ')))
    _,balance=video_balance(events)
    result=[]
    for i,e in enumerate(events):
        if e[2:5]!=[7,1,3]:
            continue
        cutoff=min((t for t in limits if t>e[1]),default=events[-1][1]+1)
        last=e
        hit=False
        for r in events[i+1:]:
            if r[1]>=cutoff or r[2:5] in ([7,1,2],[1,3,0x8001],[1,3,0x8002]):
                break
            last=r
            if r[2:5]==[1,3,0]:
                hit=True
                break
        result.append(dict(data=hit,observed_ms=last[0]-e[0],unmatched=balance.get(i),
                           music=last[9]-e[9],ch3_complete=last[6]-e[6]))
    return result


def music_intervals59(events):
    """Partition one trace by observed music START/STOP, not inferred playback."""
    if not events:
        return []
    out=[]
    start=events[0]
    phase='before'
    def close(end):
        if end is not start:
            out.append(dict(phase=phase,ms=end[0]-start[0],ticks=end[1]-start[1],
                            ch3=end[6]-start[6],ch4=end[7]-start[7],
                            video=end[8]-start[8],music=end[9]-start[9]))
    for e in events:
        if e[2:4]==[1,4] and e[4] in (0x8001,0x8002):
            close(e)
            phase='start' if e[4]==0x8001 else 'stop'
            start=e
    close(events[-1])
    return out


def longest_video59(events):
    """Measure complete DATA gaps only within a single active video stream."""
    active=False
    last=stop=ack=None
    best=None
    for e in events:
        if e[2:4]==[1,3] and e[4] in (0x8001,0x8002):
            active=e[4]==0x8001
            last=stop=ack=None
        elif active and last is not None and e[2:5]==[1,4,0x8002]:
            stop=e
        elif active and last is not None and e[2:5]==[2,3,0x8004]:
            ack=e
        elif active and e[2:5]==[1,3,0]:
            if last is not None and (best is None or e[0]-last[0]>best['ms']):
                best=dict(ms=e[0]-last[0],ticks=e[1]-last[1],after_data=last[8],
                          music=e[9]-last[9],size=e[5],ch3=e[6]-last[6],
                          last_ack_ms=None if ack is None else ack[0]-last[0],
                          since_music_stop_ms=None if stop is None else e[0]-stop[0])
            last=e
            stop=ack=None
    return best


def operator_actions(lines):
    # A diagnostic screenshot does not send a touch or a source request.
    # Treat unknown control commands as interventions, too.
    return sum(line.startswith('operator ') and line.split()[1:2]!=['screen'] for line in lines)


def review(path):
    rows = [json.loads(line) for line in (path/'events.jsonl').read_text().splitlines()]
    lines = path.with_suffix('.log').read_text(encoding='utf-8',errors='replace').splitlines()
    def field(name):
        return ast.literal_eval(next(line[len(name):] for line in lines if line.startswith(name)))
    events = field('timeline50 ')
    limits = {r.get('observed_limit',4096) for r in rows if r['event']=='progress58'}
    if len(limits)>1 or len(events)>=next(iter(limits),4096):
        raise ValueError('timeline may have wrapped, no per-stream credit proof')
    stats = field('stats58 ')
    streams, _ = video_balance(events)
    pictures = [r for r in rows if r['event']=='ack']
    samples = [r for r in rows if r['event']=='progress58' and r.get('video')]
    writes = None
    for line in lines:
        if line.startswith('tx58 '):
            bulk = ast.literal_eval(line[line.rindex('{'):])
            writes = {k:bulk.get(k,0) for k in
                      ('write_calls','write_failed','write_wait_us','write_lt_ms','read_bytes')}
    gaps = []
    for a,b in zip(samples,samples[1:]):
        if b['media'][0]!=a['media'][0] or b['media'][2]<=a['media'][2]:
            continue
        gaps.append(dict(ms=round(1000*(b['t']-a['t'])),ticks=b['ticks']-a['ticks'],
            aac=b['media'][2]-a['media'][2],wave=b['media'][4]-a['media'][4],
            complete=b['wire'][0]-a['wire'][0],fragments=b['video'][0]-a['video'][0],
            partial=[a['video'][1],b['video'][1]],out=b['video'][2]-a['video'][2],
            invalid=bool(a['wire'][4] or b['wire'][4] or b['video'][3])))
    if rows[-1]['event']!='end':
        raise ValueError('incomplete run')
    runs = scanout_runs(rows)
    if sum(r['shown'] for r in runs)!=rows[-1]['verified']:
        raise ValueError('inconsistent display history')
    trigger = any(r['event']=='music-trigger' for r in rows)
    sequence=[r['mode'] for r in runs]
    actions=operator_actions(lines)
    uninterrupted = (not actions and sequence in (['sw','dsp','sw'],['dsp','sw','dsp'])
                     and all(r['shown']>=4 for r in runs)
                     and sum(r['event']=='authenticated' for r in rows)==1
                     and sum(r['event']=='music-trigger' for r in rows)==1
                     and any(r['event']=='clear' and r.get('numbers',0)>=2 for r in rows)
                     and len(streams)==3 and all(s['unmatched']==s['failed']==0 for s in streams)
                     and rows[-1]['received']==rows[-1]['acknowledged']
                     and rows[-1]['retired']==rows[-1]['pictures']
                     and writes is not None and not writes['write_failed']
                     and rows[-1]['reason']=='cycle' and rows[-1]['released']
                     and any(r['event']=='nav' and (r.get('fm') or r.get('dmb'))
                             and not r.get('unresolved') for r in rows))
    return dict(trial=path.name,operator_actions=actions,shown=[r['shown'] for r in runs],
        music_cycle=uninterrupted if trigger else None,auth=sum(r['event']=='authenticated' for r in rows),
        starts=[r['decoder'] for r in rows if r['event']=='start58'],
        streams=streams,counts=stats,gaps=gaps,music_intervals=music_intervals59(events),bulk=writes,inputs=inputs59(events,rows,lines),
        longest_video=longest_video59(events),
        probe=next((ast.literal_eval(line[8:]) for line in lines if line.startswith('probe60 ')),None),
        retirement=retirement60(rows) if any(line.startswith('probe60 ') for line in lines) else None,
        transfer=next((ast.literal_eval(line[7:]) for line in lines if line.startswith('flow59 ')),None),
        camera=[r['numbers'] for r in rows if r['event']=='clear' and 'numbers' in r],
        stock=[{k:r[k] for k in ('dmb','fm','unresolved') if k in r}
               for r in rows if r['event']=='nav'],
        unknown=primary_only(rows),anomalies=anomalies61(rows),
        inventory61=pictures61(rows) if any(r['event']=='primary61' for r in rows) else None,
        handoff61=[{k:r[k] for k in ('event','owner','seq','matches_start','releases')}
                   for r in rows if r['event'] in ('unverified-primary61','no-target61')],
        primary61=[{k:r[k] for k in ('at_failure','matches_first','nonblack','phase')}
                   for r in rows if r['event']=='primary61'],
        route62=[dict(seconds=r['t'],shown=r['verified'],counts=r['counts'])
                 for r in rows if r['event']=='route62'],
        map62=[r for r in rows if r['event']=='map62-transition'],
        transition=[r['event'] for r in rows if r['event'].endswith('transition')],
        dsp_lcd=sum(r['lcd']['visible'] for r in pictures),
        last=rows[-1])


if __name__=='__main__':
    print(json.dumps([review(Path(arg)) for arg in sys.argv[1:]],indent=2))
