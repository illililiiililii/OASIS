"""For the virtual test peer only. No payload capture. Bound every outstanding credit."""
from i30_receiver.wire import FrameReader, ENCRYPTED, FIRST, LAST, BULK


class Meter:
    def __init__(self):
        self.consumed = 0
        self.active = {}
        self.done = []
        self.last = (0, 0)

    def edge(self, when):
        if len(when) != 2 or any(n < last for n, last in zip(when, self.last)):
            raise ValueError('non-monotonic virtual wire clock')
        self.last = when
        return when

    def queued(self, channel, code, backlog, framed, when):
        if (channel not in (3, 4, 6) or code not in (0, 1) or channel in self.active or
                len(self.done) >= 256 or not 0 <= backlog <= 65536):
            raise ValueError('unexpected or overlapping synthetic credit')
        reader = FrameReader()
        frames = list(reader.feed(framed))
        if reader.buffer or not frames:
            raise ValueError('fragment missing at source')
        offset = self.consumed + backlog
        fragments = []
        for i, frame in enumerate(frames):
            flags = ENCRYPTED | (FIRST if i == 0 else 0) | (LAST if i+1 == len(frames) else 0)
            if frame.channel != channel or frame.flags != flags:
                raise ValueError('mixed message or wrong channel')
            header = 8 if (flags & BULK) == FIRST else 4
            end = offset + header + len(frame.payload)
            fragments.append(dict(start=offset, body=offset+header, stop=end,
                                  first=None, body_start=None, final=None, reads=0))
            offset = end
        self.active[channel] = dict(channel=channel, code=code, queued=self.edge(when),
                                    backlog=backlog, fragments=fragments)

    def consume(self, count, when):
        if not 0 < count <= 512:
            raise ValueError('unexpected endpoint size')
        edge = self.edge(when)
        end = self.consumed + count
        for item in self.active.values():
            for frag in item['fragments']:
                if end <= frag['start'] or self.consumed >= frag['stop']:
                    continue
                frag['reads'] += 1
                if frag['first'] is None:
                    frag['first'] = edge
                if end > frag['body'] and frag['body_start'] is None:
                    frag['body_start'] = edge
                if end >= frag['stop']:
                    frag['final'] = edge
        self.consumed = end

    def ack(self, channel, when):
        item = self.active.get(channel)
        if item is None or any(f['final'] is None for f in item['fragments']):
            raise ValueError('orphan ACK or transport still pending')
        item['ack'] = self.edge(when)
        self.done.append(self.active.pop(channel))

    def snapshot(self):
        if self.active:
            raise ValueError('missing credit return')
        return self.done
