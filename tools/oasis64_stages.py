"""Scalar PC-only measurements. Never record USB contents, identifiers or plaintext."""
from collections import defaultdict
from statistics import median
from struct import Struct
from time import monotonic_ns

ROW = Struct('<QQ6I')  # ns, CE ticks, kind, channel, argument, size, Music DATA, USB read id


class Stages:
    def __init__(self, monitor):
        self.m = monitor
        self.data = bytearray(ROW.size * 65536)
        self.used = self.reads = self.dropped = 0
        self.origin = monotonic_ns()
        original = monitor.note

        def note(kind, ch, code, size):
            if kind >= 64 or kind in (1, 2, 3, 11):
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


def analyze(rows):
    """Account for intervals between adjacent, same-stream music DATA observations."""
    samples = defaultdict(list)
    periods = []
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
    return {key:[len(values),round(median(a for a,b in values)/1e6,3),
                 round(median(b for a,b in values)*1000/32768,3)]
            for key,values in samples.items()}


if __name__ == '__main__':
    import json
    import sys
    from pathlib import Path
    raw = Path(sys.argv[1]).read_bytes()
    if len(raw)>ROW.size*65536:
        raise ValueError('unbounded trace')
    print(json.dumps(analyze(list(ROW.iter_unpack(raw))), indent=2))
