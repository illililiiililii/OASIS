"""Summarize numeric A009 lab traces without copying phone content."""
from ast import literal_eval
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HZ = 32768


def pcm_run(lines):
    """Longest run of music DATA with no intervening video or music restart."""
    rows = []
    longest = []
    for line in lines:
        if not line.startswith('rxmeta '):
            continue
        fields = line.split()
        t, ch, typ, n = map(int, fields[1:5])
        if (ch, typ, n) == (4, 0, 8202) and len(fields) == 7:
            rows.append((t, float(fields[5])))
            if len(rows) > len(longest):
                longest = rows
        elif ch in (3, 4):
            rows = []
    if not longest:
        return None
    first = longest[0]
    def span(last):
        return dict(guest_s=round((last[0]-first[0])/HZ, 4),
                    wall_s=round(last[1]-first[1], 3))
    return dict(first=first[0], last=longest[-1][0], packets=len(longest),
                span=span(longest[-1]),
                first_151=span(longest[150]) if len(longest)>=151 else None)


def session(path):
    data = path.read_bytes()
    lines = data.decode('utf-8-sig').splitlines()
    if 'OEM A009 installed trio verified before and after RAM-only credentials and preferences' not in lines:
        raise ValueError('not the installed A009 test')
    events = {}
    clocks = {'auth':'TLS 1.2 authenticated', 'complete':'AUTH_COMPLETE sent',
              'discovery':'authenticated service discovery completed',
              'first':'projection frame presented', 'yield':'yielded to the stock display',
              'cancel':'USB read cancelled', 'goodbye':'authenticated GOODBYE reply'}
    for name, label in clocks.items():
        events[name] = [int(l.split()[1]) for l in lines if l.startswith('trace ') and label in l]
    for name, key, index in [('loss','focus-loss ',1), ('loss_return','loss-result ',1),
                             ('rear','issued rear ',2), ('clear','issued clear ',2),
                             ('picture','picture-ready ',1)]:
        events[name] = [int(l.split()[index]) for l in lines if l.startswith(key)]
    events['present'] = [int(l.split()[1]) for l in lines if l.startswith('trace ') and
                         'DirectDraw UYVY output presented' in l]
    for op in ('radio', 'media', 'dmb', 'phone', 'nav'):
        issued = [int(l.split()[2]) for l in lines if l.startswith('issued ' + op + ' ')]
        if issued:
            events[op] = issued
    focus = [(int(l.split()[1]), int(l.split()[2])) for l in lines if l.startswith('focus-request ')]
    rx = [tuple(map(int, l.split()[1:5])) for l in lines if l.startswith('rxmeta ')]
    states = [json.loads(l) for l in lines if l.startswith('{"t":')]
    counts = [literal_eval(l[7:]) for l in lines if l.startswith('counts ')]
    counts.extend(literal_eval(l.split(' ', 1)[1]) for l in lines if l.startswith('guest_stopped {'))
    resources = [literal_eval(l[11:]) for l in lines if l.startswith('last-stats ')]
    finish = [literal_eval(l[6:]) for l in lines if l.startswith('final ')]
    pts = Counter(int(l.split()[1]) for l in lines if l.startswith('pts-step '))
    def next_time(key, start, stop):
        return next((v for v in events[key] if start <= v < stop), None)
    def seconds(a, b):
        if a is not None and b is not None:
            return round((b-a)/HZ, 4)
    cycles = []
    for i, t in enumerate(events['rear']):
        end = (events['rear'] + [1 << 62])[i+1]
        y = next_time('yield',t,end)
        loss = next_time('loss_return',t,end)
        clear = next_time('clear',t,end)
        pic = next_time('picture',clear,end) if clear else None
        stop = next((a for a,c,m,n in rx if t<=a<end and (c,m)==(4,32770)), None)
        late = [a for a,c,m,n in rx if (y or t)<=a<(stop or pic or end) and (c,m,n)==(4,0,8202)]
        # UART flush may be before or after the window callback. Record the
        # last DirectDraw marker within this cycle independently of that callback.
        pos = max((v for v in events['present'] if clear and clear <= v < end), default=None)
        cycles.append(dict(present=pos, clear_to_present_s=seconds(clear,pos), rear=t, clear=clear, picture=pic, rear_to_yield_s=seconds(t,y),
                           yield_to_loss_return_s=seconds(y,loss), yield_to_stop_s=seconds(y,stop),
                           clear_to_picture_s=seconds(clear,pic), late_8192=len(late),
                           late_after_loss_return=sum(a>loss for a in late) if loss else None))
    touches = [int(l.split()[-1]) for l in lines if l.startswith('input-sent ')]
    result = dict(longest_music_without_video=pcm_run(lines), log_sha256=sha256(data).hexdigest(), ticks=events, cycles=cycles,
                  video_pushes=max((c.get(0x65ec,0) for c in counts), default=0),
                  inputs=touches, pcm=Counter(n-10 for _,ch,m,n in rx if ch==4 and m==0),
                  pts_deltas=pts.most_common(4), video_faults=sum(l.startswith(('DECODE_ERROR','rejected')) for l in lines),
                  nonzero_dma_bytes=max((c.get(('nz',1208434696),0) for c in counts), default=0),
                  final_resources=resources[-1] if resources else None,
                  nonzero_wave_writes=max((c.get(('wave',(44100,2,16)),0) for c in counts), default=0),
                  final=finish[-1] if finish else None)
    if focus:
        result['focus_requests'] = focus
    samples = [s for s in states if s.get('stats')]
    if samples:
        result['sampled_s'] = samples[-1]['t']-samples[0]['t']
        result['timeline'] = [dict(t=s['t'], **{k:s['stats'][k] for k in ('live','peak','allocs','handles')})
                              for s in samples[:-1:8]+samples[-1:]]
        result['last_sample'] = samples[-1]['stats']
        result['usb'] = samples[-1]['bulk']
    return result


if __name__=='__main__':
    print(json.dumps([session(Path(p)) for p in sys.argv[1:]],indent=2))
