"""OASIS. Correlate non-identifying samples. A submission is not a display."""
import json
import re
import sys
from pathlib import Path
from av13_report import report
from phone17_report import bench


def rows(path):
    return [json.loads(s) for s in path.read_bytes().splitlines() if s.endswith(b'}')]


def groups(units):
    """Reassemble timing only, without assuming every message is a frame."""
    active=None
    for start,end,flags,size in units:
        if start>end or not flags&8 or not size:
            raise ValueError('invalid interval')
        if flags&1:
            if active is not None:
                raise ValueError('duplicate start')
            active=start
        if active is None:
            raise ValueError('missing start')
        if flags&2:
            yield active,end
            active=None
    # A live snapshot can end in an unfinished message.


def gesture(events, samples, release, units, *, lookback=.55):
    if any(a['t'] >= b['t'] for a,b in zip(samples,samples[1:])):
        raise ValueError('sample order')
    before = [i for i in samples if i['t'] <= release]
    if not before or before[-1]['groups'] not in (1,9):
        raise ValueError('unknown control')
    start = before[-1]['groups']
    later = [i for i in samples if i['t']>release]
    edge = next((i['t'] for i in later if i['groups']==10-start), None)
    end = min(edge or release+90,release+90)
    observed = [i for i in events if release-lookback < i['t'] <= end]
    down = [i for i in observed if i['event']=='OASIS17 DOWN sent']
    up = [i for i in observed if i['event']=='OASIS17 UP sent']
    row = dict(initial=start,downs=len(down),ups=len(up),change_ms=None)
    if len(down)!=1 or len(up)!=1 or up[0]['t']<=down[0]['t']:
        return row
    t = up[0]['t']
    ms = lambda x:round(1000*x,2)
    row['release_to_up_ms']=ms(t-release)
    if not edge or edge>end or t>=edge or any(i['event']=='i30 CE projection yielded' for i in observed):
        return row
    row['change_ms']=ms(edge-release)
    row['up_to_change_ms']=ms(edge-t)
    for label in ('packet','DD copy','DD accepted','ACK sent'):
        hits=[i['t'] for i in observed if i['event']=='OASIS17 '+label and i['t']>t]
        if hits:
            row['first_'+label.replace(' ','_')+'_ms']=ms(hits[0]-t)
            row[label.replace(' ','_')+'_markers']=len(hits)
    window=[(a,b,size) for a,b,flags,size in units if t<b<=edge]
    # The first and final fragments may straddle UP even if each
    # individual transport unit lies completely to one side.
    joined=[(a,b) for a,b in groups(units) if t<b<=edge]
    row.update(completed_messages=len(joined),messages_straddling_up=sum(a<t for a,b in joined))
    row.update(completed_units=len(window),already_started=sum(a<t for a,b,_ in window),
               bytes_completed=sum(s for _,_,s in window),
               rx_span_sum_ms=ms(sum(b-max(a,t) for a,b,_ in window)))
    return row


def capture(run, folder=None):
    def path(ext):
        p,=run.glob('*.'+ext)
        return p
    obs=rows(path('boot16.jsonl'))
    av=report(rows(path('av13.jsonl')))
    bulk=path('usb-host.log').read_bytes()
    units=[(float(a),float(b),int(flags),int(n)) for a,b,flags,n in re.findall(
        rb'OASIS17 RX ([\d.]+) ([\d.]+) (\d+) (\d+)',bulk)]
    data=bench(run,usb=bulk)
    if data['invalid_meter'] or data['protected_video_units']!=len(units):
        raise ValueError('invalid transport trace')
    data['joined']=len(list(groups(units)))
    data.pop('touch')
    data['icons']={}
    for f in sorted(folder.glob('icon17*.release')) if folder is not None else ():
        data['icons'][f.stem]=gesture(obs,rows(f.with_suffix('.jsonl')),int(f.read_text().strip())/1e6,units)
    data['camera']=av
    first=next(i['t'] for i in obs if i['event']=='FF10: DD accepted')
    data['first_dd_to_last_rx_s']=round(units[-1][1]-first,3)
    data['largest_rx_gap_s']=round(max(b[0]-a[1] for a,b in zip(units,units[1:])),3)
    return data


if __name__=='__main__':
    print(json.dumps(capture(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
