"""Scalar PC-only measurements. Never record USB contents, identifiers or plaintext."""
from collections import defaultdict
from statistics import median
from struct import Struct
from time import monotonic_ns

MAX_ROWS = 131072  # PC only; independent AAC adds two markers per job
ROW = Struct('<QQ6I')  # ns, CE ticks, kind, channel, argument, size, Music DATA, USB read id


class Stages:
    def __init__(self, monitor):
        self.m = monitor
        self.data = bytearray(ROW.size * MAX_ROWS)
        self.used = self.reads = self.dropped = 0
        self.origin = monotonic_ns()
        original = monitor.note

        def note(kind, ch, code, size):
            # 13/4 is the existing CE marker for a fresh LC decoder opened
            # after the bounded same-START echo. Never infer this from DATA.
            if kind >= 64 or kind in (1, 2, 3, 11) or (kind, ch) == (13, 4):
                self.add(kind, ch, code, size)
            if kind < 64:
                original(kind, ch, code, size)
        monitor.note = note
        monitor.stages64 = True

    def add(self, kind, ch, a, b):
        if self.used == len(self.data):
            self.dropped += 1
            return
        ROW.pack_into(self.data, self.used, monotonic_ns()-self.origin, self.m.clock(),
                      kind, ch, a, b, self.m.stats['music_data'], self.reads)
        self.used += ROW.size

    def watch(self, port):
        invoke = port.backend.invoke

        def call(fn, *args, **kwargs):
            name = getattr(fn, '__name__', '')
            if name not in ('read', 'write'):
                return invoke(fn, *args, **kwargs)
            ch = 1 if name == 'read' else 2
            self.reads += int(ch == 1)
            self.add(75, ch, 0, 0)
            try:
                result = invoke(fn, *args, **kwargs)
            except Exception:
                self.add(77, ch, 0, 0)
                raise
            self.add(76, ch, 0, len(result) if ch == 1 else int(result))
            return result
        port.backend.invoke = call

    def save(self, folder):
        with (folder / 'stages64.bin').open('xb') as f:
            f.write(memoryview(self.data)[:self.used])
        print('stages64', self.used // ROW.size, 'truncated', self.dropped, flush=True)


def analyze(rows, *, budget=None):
    """Account for intervals between adjacent, same-stream music DATA observations."""
    samples = defaultdict(list)
    periods = []
    blocks = []
    start = None
    for i, row in enumerate(rows):
        _, _, event, channel, code, size, seq, request = row
        if event != 1:
            continue
        previous, start = start, None
        if channel != 4 or code != 0:
            continue
        start = i
        if previous is None or rows[previous][6] + 1 != seq:
            continue
        block = rows[previous:i+1]
        marks = [(r[2],r[3]) for r in block]
        # Never pair an ACK or a decode across START/STOP or a control message.
        if (marks.count((11,4)) != 1 or marks.count((2,4)) != 1
                or any(r[2] in (3,77) or (r[2]==2 and (r[3],r[4])!=(4,0x8004))
                       or (r[2]==11 and r[4]!=4096) for r in block)):
            continue
        if any(b[0]<a[0] or b[1]<a[1] or b[7]-a[7] not in (0,1)
               for a,b in zip(block,block[1:])):
            continue
        if budget is not None:
            blocks.append(block)
        periods.append((row[0]-block[0][0],row[1]-block[0][1]))
        for name,left,right in (
            ('aac',(74,4),(11,4)), ('wave',(72,4),(73,4)),
            ('ack_encrypt',(70,4),(71,4)), ('ack_to_next_in',(2,4),(64,1)),
            ('usb_in',(64,1),(65,1)), ('usb_out',(64,2),(65,2)),
            ('read_host',(75,1),(76,1)), ('write_host',(75,2),(76,2)),
            ('sleep_in',(66,1),(67,1)), ('sleep_out',(66,2),(67,2)),
            ('tls_to_plaintext',(68,4),(69,4)), ('assembled',(69,4),(1,4)),
            ('pcm_to_ack',(11,4),(2,4)), ('ack_to_data',(2,4),(1,4))):
            t = None
            for mark, item in zip(marks,block):
                if mark == left:
                    t = item
                elif t and mark == right:
                    samples[name].append((item[0]-t[0],item[1]-t[1]))
                    t = None
    if not periods:
        raise ValueError('no uninterrupted AAC periods')
    samples['period'] = periods
    if budget is not None:
        budget.update(wait_budget(blocks))
    return {key:[len(values),round(median(a for a,b in values)/1e6,3),
                 round(median(b for a,b in values)*1000/32768,3)]
            for key,values in samples.items()}


def wait_budget(blocks):
    """Disjoint CE wait intervals; a backend return need not mean HCD completion."""
    total = [0, 0]
    waits = {1:[0]*6, 2:[0]*6}
    periods = 0
    for block in blocks:
        active = None
        matched = []
        for row in block:
            _, _, kind, ch, code, _, _, req = row
            if kind==66:
                if active or ch not in waits:
                    break
                active, complete = row, None
            elif kind==76 and active and ch==active[3]:
                complete = row
            elif kind==67:
                if not active or active[3:5]!=row[3:5]:
                    break
                matched.append((active,complete,row))
                active = None
        else:
            if active:
                continue
            periods += 1
            for i in (0,1):
                total[i] += block[-1][i]-block[0][i]
            for start,host,end in matched:
                counts = waits[start[3]]
                counts[0] += 1
                counts[1] += end[0]-start[0]
                counts[2] += end[1]-start[1]
                if host:
                    counts[3] += 1
                    counts[4] += end[0]-host[0]
                counts[5] += 1 if start[4]>1 else 3 if start[4] else 10
    if min(total)<=0:
        return {}
    result = dict(periods=periods, wall_ms=round(total[0]/1e6,3),
                  guest_ms=round(total[1]*1000/32768,3))
    for ch,name in [(1,'in'),(2,'out')]:
        calls,wall,ticks,returns,tail,requested = waits[ch]
        result[name] = dict(calls=calls,requested_ms=requested,wall_ms=round(wall/1e6,3),
                            guest_ms=round(ticks*1000/32768,3),
                            backend_returns_inside=returns,after_return_ms=round(tail/1e6,3))
    result['wall_wait_pct']=round(100*sum(x[1] for x in waits.values())/total[0],2)
    result['guest_wait_pct']=round(100*sum(x[2] for x in waits.values())/total[1],2)
    return result


def streaming(rows):
    """Count decoded samples between DATA markers, and early reads by matching request id."""
    result = defaultdict(int)
    pending = None
    music = []
    for ns,tick,kind,ch,code,size,seq,req in rows:
        if (kind,ch,code)==(1,4,0):
            music.append((ns,tick,seq))
        if (kind,ch)==(11,4):
            result['pcm_blocks'] += 1
            result['pcm_bytes'] += code
            if code != 4096:
                result['other_blocks'] += 1
        if (kind,ch)==(64,1):
            pending = None
            if size==0 and code==512:
                result['early_in'] += 1
                pending = [req+1, seq, False, False, False]
        if pending is None:
            continue
        if kind==77 or req>pending[0]:
            pending = None
        elif (kind,ch)==(76,1) and req==pending[0] and size>0:
            pending[2] = True
        elif (kind,ch)==(11,4) and seq==pending[1]+1:
            pending[3] = True
            result['host_return_before_pcm'] += int(pending[2])
        elif (kind,ch,code)==(2,4,0x8004) and pending[3]:
            pending[4] = True
            result['host_return_before_ack'] += int(pending[2])
        elif (kind,ch)==(65,1):
            if pending[4] and pending[2] and req==pending[0] and 0<code<=512:
                result['collected_after_ack'] += 1
            pending = None
    if (len(music)>1 and len(music)==result['pcm_blocks'] and not result.get('other_blocks')
            and not any(r[2]==1 and r[3]==4 and r[4]!=0 and music[0][0]<r[0]<music[-1][0] for r in rows)
            and all(b[2]==a[2]+1 and b[0]>a[0] and b[1]>a[1] for a,b in zip(music,music[1:]))):
        seconds=(len(music)-1)*1024/48000
        for i,name,scale in ((0,'host',1e9),(1,'guest',32768)):
            elapsed=(music[-1][i]-music[0][i])/scale
            result[name+'_span_s']=round(elapsed,4)
            result[name+'_realtime_pct']=round(100*seconds/elapsed,2)
    return dict(result)


if __name__ == '__main__':
    import json
    import sys
    from pathlib import Path
    raw = Path(sys.argv[1]).read_bytes()
    if len(raw)>ROW.size*MAX_ROWS:
        raise ValueError('unbounded trace')
    rows = list(ROW.iter_unpack(raw))
    budget = {}
    print(json.dumps({'stream': streaming(rows), 'ms': analyze(rows,budget=budget),
                      'waits':budget}, indent=2))
